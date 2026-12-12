# Reference Keyframes (`style-reference/ref-keyframes/`)

Drop 6–8 compact reference frames (`.jpg` or `.png`, `< 500 KB` total) extracted from your target `@zackdfilms` benchmark Short here so `scripts/visual_critic.mjs` compares every rendered shot directly against them alongside `styles/zackdfilms-master-rubric.md`.

Example FFmpeg extraction command (run in cloud or when staging a clip):
```bash
ffmpeg -i reference.mp4 -vf "fps=1/5,scale=540:-1" -q:v 4 style-reference/ref-keyframes/ref-%02d.jpg
```

Note: During Phase 2 setup no local `.mp4` reference video was present in `style-reference/`; `scripts/visual_critic.mjs` automatically reads any `.jpg`/`.png` files placed here and always enforces the 10-point rubric in `styles/zackdfilms-master-rubric.md`.
