"""Search Roblox metadata, verify offline receipts or import authorized classic items."""

import argparse
import json
import math
import os
from pathlib import Path
import sys
import tempfile
from urllib.parse import urlencode
from urllib.request import urlopen

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "bounce/core"), str(ROOT / "bounce/tools")]
import catalog160 as catalog
import city160


def get(url):
    with urlopen(url, timeout=12) as response:
        return json.load(response)


def metadata(asset, types):
    data = get(f"https://economy.roblox.com/v2/assets/{asset}/details")
    creator = data["Creator"]
    if (
        data["AssetId"] != asset
        or data["AssetTypeId"] not in types
        or not creator.get("CreatorTargetId")
    ):
        raise ValueError(f"Wrong Roblox slot or missing creator for {asset}")
    return [
        data["AssetTypeId"],
        creator["CreatorType"],
        creator["CreatorTargetId"],
        data["Name"],
    ]


def search(keyword, offline):
    if not offline:
        try:
            query = urlencode(dict(Keyword=keyword, Category=3, Limit=10))
            result = get("https://catalog.roblox.com/v1/search/items/details?" + query)
            ids = [
                row["id"]
                for row in result["data"]
                if row["itemType"] == "Asset"
                and row.get("assetType") in catalog.SLOTS | {11, 12}
            ]
            if ids:
                return {i: metadata(i, catalog.SLOTS | {11, 12}) for i in ids}
        except (OSError, ValueError, KeyError) as e:
            print("Using offline index.", type(e).__name__, file=sys.stderr)
    return {
        i: v
        for i, v in catalog.library()[0].items()
        if keyword.casefold() in v[-1].casefold()
    }


def install(args):
    from rbx import fetch

    if not args.licensed:
        raise ValueError("Confirm authorization for use with --licensed")
    root = catalog.LOCAL
    root.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=root) as temp:
        tmp = Path(temp)
        if args.command == "import-model":
            from rbx import model

            item = metadata(args.id, {10})
            model.OUT = str(tmp)
            path, meta = model.convert(args.id)
            folder = Path(path)
            if not all(
                math.isfinite(x) and 0 < x < 500 for x in meta["size_studs"]
            ) or meta["stats"].get("mesh_fail"):
                raise ValueError("Incomplete model or out-of-range bounds")
            entry = dict(
                id=args.id,
                item=item,
                source=f"https://create.roblox.com/store/asset/{args.id}",
                files={x.name: catalog.digest(x) for x in folder.iterdir()},
                size=meta["size_studs"],
            )
            dest = root / "models" / str(args.id)
        else:
            import build_avatar

            if not args.name.replace("_", "").isalnum() or not args.name.isascii():
                raise ValueError("Use letters, digits and underscores")
            if not os.environ.get("LOCALAPPDATA"):
                raise ValueError(
                    "New R6 builds need installed Roblox content on Windows. Cached looks work offline."
                )
            key = "local160_" + args.name
            spec = json.loads((ROOT / "avatars_classic/noir.json").read_bytes())
            spec.update(
                name=key, shirt=args.shirt, pants=args.pants, accessories=args.accessory
            )
            spec.pop("outfit", None)
            items = {
                args.shirt: metadata(args.shirt, {11}),
                args.pants: metadata(args.pants, {12}),
            }
            for i in args.accessory:
                items[i] = metadata(i, catalog.SLOTS)
            if len(set(args.accessory)) != len(args.accessory):
                raise ValueError("Repeated accessory")
            for i in items:
                fetch.fetch(i)
            spec_file = tmp / "spec.json"
            spec_file.write_text(json.dumps(spec))
            build_avatar.build(str(spec_file), out_root=str(tmp))
            folder = tmp / key
            entry = dict(items=items, look=catalog.record(spec, folder, items))
            dest = root / key
        (folder / "receipt.json").write_text(json.dumps(entry, indent=2))
        dest.parent.mkdir(parents=True, exist_ok=True)
        if dest.exists():
            raise ValueError(
                "Already installed. Use a unique look or reuse this asset."
            )
        folder.rename(dest)
        return entry


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    s = commands.add_parser("search")
    s.add_argument("keyword")
    s.add_argument("--offline", action="store_true")
    commands.add_parser("verify")
    commands.add_parser("residents")
    commands.add_parser("locations")
    commands.add_parser("props")
    s = commands.add_parser("import-look")
    s.add_argument("name")
    for slot in ("shirt", "pants"):
        s.add_argument("--" + slot, type=int, required=True)
    s.add_argument("--accessory", type=int, action="append", default=[])
    m = commands.add_parser("import-model")
    m.add_argument("id", type=int)
    for p in (s, m):
        p.add_argument("--licensed", action="store_true")
    args = parser.parse_args()
    if args.command == "verify":
        items, looks = catalog.library()
        keys = sorted(
            [*looks, *(p.name for p in catalog.LOCAL.glob("local160_*") if p.is_dir())]
        )
        output = {"items": len(items), "looks": {k: catalog.verify(k) for k in keys}}
    elif args.command == "search":
        output = {
            i: dict(metadata=row, url=f"https://www.roblox.com/catalog/{i}")
            for i, row in search(args.keyword, args.offline).items()
        }
    elif args.command == "residents":
        output = city160.registry()
    elif args.command in ("locations", "props"):
        import setinfo, propinfo

        output = sorted(
            setinfo.SETS
            if args.command == "locations"
            else set(propinfo.PROPS) - set(propinfo.WEAR)
        )
    else:
        output = install(args)
    print(json.dumps(output, indent=2))


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, RuntimeError, KeyError) as e:
        raise SystemExit(str(e)) from None
