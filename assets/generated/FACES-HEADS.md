# Dynamic Head expression swap (Marketplace Heads, Most Favorited)

ALL characters, including dynamic-head identity actors (Noir Rebellious,
Polly princess), swap to the same head mesh per explicit non-neutral beat
`face:<expr>` using `assets/generated/heads_dynamic/<expr>/` (mesh scaled to
classic head bounds, smooth normals, texture composited opaque over cast
skin #e8b995). Whole-head swap: while an expression is active the identity
head mesh is hidden and only the expression head renders; hair/cap/glasses
AND moustache/beard stay at their neutral fit (Principal Cole keeps his
moustache during expressions, Azhar 2026-12-17). Alignment rule: the expression head sits at exactly the identity head
position and scale, same top/bottom bounds, no raise and no grow (the old
0.18-0.28 stud raise + 1.12x height pushed heads through hair/caps).
`neutral` (or no face) restores the whole identity head and accessories.
Visibility switches instantly
so exactly one head renders at every frame (no double face).
Automatic blink keeps the identity blink variant (`faces_dynamic/blink.png`
for dynamic heads, flat blink decal for classic heads) so identity does not
flicker; only an explicit `face:"blink"` uses the global blink head below.
Rebuild: `python tools/build_heads_dynamic.py` (PC Roblox key; no purchases).
Accessories (cap/hair/glasses) stay parented to the Head part and remain attached.

| expr | bundle | name | creator | price R$ | favorites |
|---|---|---|---|---|---|
| angry | 896296 | Upset Angry Rage Scene Face (Recolorable) | Lastinker | 75 | - |
| blank | 1952 | Faceless | infchris | 75 | 422717 |
| blink | 86776987494795 | Chibi Retro Wink Brown | BAERI | 75 | 69881 |
| blushing | 91081 | Animated Cute Blush Face | Bad_B0y | 75 | 199633 |
| cry | 63075 | Animated Crying Chibi | Bad_B0y | 75 | 91921 |
| dizzy | 154227598351945 | Cute Dizziness Overwhelmed face | Heisei trinkets | 75 | 101419 |
| evil | 1601912 | Evil Smirk | VireDero | 75 | 112600 |
| furious | 195694403218853 | hmph! angry chibi face | 2 3 | 75 | 52797 |
| grin | 231497873499598 | low quality small grin | cxffee. | 75 | 97227 |
| happy | 93808226926689 | Super Super Happy Face Cheeks | pettbles | 75 | 161225 |
| joy | 1187295 | Silly Smile | VireDero | 75 | 310658 |
| love | 140759176994370 | Starstruck Face | Unico! | 75 | 67980 |
| neutral | 949 | Man Face | Roblox | 0 | 361855 |
| pain | 390542 | Yikes.. | Tsuwukiz | 75 | - |
| sad | 14686035203029 | Crying Face | BeigeDwarfBunny | 75 | 76932 |
| scream | 622700 | Surprised Scene Fang Face | asteriiez | 75 | 92685 |
| shock | 54837545001237 | Suprised Face (Cheeks) | Unico! | 75 | 197660 |
| sleep | 13407275988460 | Sleek Tired Girl (Lowered,Black,v2) | 42ider | 75 | - |
| smug | 132921897850212 | Animated Kawaii Chibi Smug Face- Heart | BenereV2 | 75 | 126776 |
| sob | 243457683095487 | Crying Chibi Face (Recolorable) | Angeltician | 75 | 64006 |
| sus | 934798 | Suspicious Eyes Girl Face | Vickytoriaah_Faces | 75 | 70496 |
| talk | 966 | Squiggle Mouth | Roblox | 250 | 86381 |
| teary | 2595596911974 | white kawaii puppy doll pleading kitty eyes moe | BLUSH!NG | 75 | 57744 |
| terror | 167466115097729 | neutral scared moe cutie anime face | fading | 75 | 50292 |
| worried | 248730735947902 | Whimsy Mochi doll Worry Pout swirls face | Heisei trinkets | 75 | 181329 |

Replacements vs first mapping: angry Angry Diamond -> Sleek Displeased LO v2
(diamond shape unreadable) -> Upset Angry Rage Scene Face 2026-12-17
(Sleek Displeased read as merely displeased, not angry; Upset Rage has
readable angled angry brows/eyes + gritted mouth on all cast, tested
against Sleek Downturned Angry Girl, Very Angry Annoyed, Angry Woman,
cute angry moe, hmph and Angry Red Glow), pain [ANIMATED] Pain -> Yikes.. (grimace),
sleep Animated Sleepy Chibi Doll -> Sleek Tired Girl (eyes open -> lowered tired eyes).

Limitations: UGC heads are not purchased (buy officially for channel rights);
skin tone baked #e8b995; chibi features sit low and hair fringes can cover eyes;
mood/FACS animation not used, expression is the static head mesh.
