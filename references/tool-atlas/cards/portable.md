# portable — Setup / operator

**Operation:** Check dependencies and choose an existing render/video fallback; stream rendered frames to a video encoder or GIF.
**Look for it when:** Check optional dependencies and rendering availability
**Returns / produces:** Environment report; MP4/GIF
**Limits / fallback:** NumPy/SciPy/Pillow required; compiler optional; fallback GIF and simpler geometry when appropriate
**Transfer ideas:** A synthetic diagnostic or an authored animation can use the same output pipeline.
**Read:** `scripts/stable/portable.py`; `references/production-patterns.md`

```python
main()
video(path, frames, size, rate)
```

**Practical notes:** Run python scripts/stable/portable.py once. For measured process time when /usr/bin/time is absent, use Bash time -p or Python time.perf_counter/process_time. Keep end-to-end agent time separate from build/export and renderer timings.

CLI example from skill root:
```sh
python scripts/stable/portable.py
```

**Adjacent candidates:** `construction_reuse`, `finish`, `multi_camera`, `parts`, `preview`, `textured`.

