# foadsf.github.io

My personal website: https://foadsf.github.io/

Plain HTML, CSS and a little JavaScript, served by GitHub Pages.

The collaborations pages are generated. To change one, edit `tools/collaborations.json` and run:

```
python tools/build_collaborations.py
```

The build stops if a picture is used for two people, is missing, or has no source. `python tools/build_collaborations.py --check` runs the same checks without writing anything.

Pictures are prepared by `tools/prepare_images.py` from originals I keep locally, and the few diagrams by `tools/draw_diagrams.py`. Both need Pillow and NumPy.
