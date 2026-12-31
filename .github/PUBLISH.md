# OpenStudy repository settings

GitHub does not apply [repository.json](repository.json) automatically. Once the official repository exists, confirm its owner and name with `gh repo view`. From the project root, use the following command to set the homepage, update the description and add the topics without removing existing ones.

```sh
python3 - <<'PY'
import json
import subprocess
from pathlib import Path

settings = json.loads(Path(".github/repository.json").read_text(encoding="utf-8"))
args = ["gh", "repo", "edit", "--homepage", settings["homepage"], "--description", settings["description"]]
for topic in settings["topics"]:
    args.extend(["--add-topic", topic])
subprocess.run(args, check=True)
PY
```

In the repository’s **Settings → General → Social preview**, upload [social-preview.png](../docs/social-preview.png). Check the preview and the README on the repository home page. The [10-second GIF](../docs/openstudy.gif) links to the interactive demo.

## Static demo and release

The project site is served from the root of the `gh-pages` branch. From the project environment, run `python scripts/build_site.py` and `python scripts/check_site.py --channel chrome`. Deploy only the contents of `dist/site/`, including `.nojekyll`. Keep Git metadata outside the build directory and use a fast-forward push.

For each release, update the download links in the site and both guides. Build a source ZIP from the tested commit with a single versioned top-level folder. Publish the matching tag, ZIP, SHA-256 checksum and notes. Check the public URL with `python scripts/check_site.py --channel chrome --url https://dylanduong-work.github.io/OpenStudy/` and verify the downloaded ZIP against its checksum.
