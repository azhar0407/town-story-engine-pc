# Sound effect sources

- `step_*`, `hit_*`, `punch*`, `metal*`, `wood_knock`, `plate`, `cloth`, `door_*`, `ui_*`: Kenney "Impact Sounds", "RPG Audio", "Interface Sounds" (kenney.nl), CC0 1.0 public domain.
- `bodyfall_*`, `whoosh_*`, `bird_*`, `fire_alarm`, `bus_pass`, `amb_*`: BigSoundBank.com (Joseph Sardin), royalty-free, free for commercial use. Do not resell the raw sounds.

Rebuild with `python bounce/tools/build_sfx_lib.py <kenney_extract_dir> <bigsoundbank_mp3_dir>`.
- `siren`, `school_bell`, `sting`, `crowd_gasp`: synthesized in-house 2026-12-15 (numpy, upgrade 4b), no third-party audio. Plan usage: `"sfx": [["siren", "w5", 0.5]]` (aliases: police_siren, bell, gasp, dramatic_sting).
