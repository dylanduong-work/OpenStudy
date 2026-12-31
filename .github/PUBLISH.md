# OpenStudy repository settings

GitHub does not apply [repository.json](repository.json) automatically. Once the official repository exists, confirm its owner and name with `gh repo view`. From the project root, use the following command to set the description and add the topics without removing existing ones.

```sh
python3 - <<'PY'
import json
import subprocess
from pathlib import Path

settings = json.loads(Path(".github/repository.json").read_text(encoding="utf-8"))
args = ["gh", "repo", "edit", "--description", settings["description"]]
for topic in settings["topics"]:
    args.extend(["--add-topic", topic])
subprocess.run(args, check=True)
PY
```

In the repository’s **Settings → General → Social preview**, upload [social-preview.png](../docs/social-preview.png). Check the preview and the README on the repository home page. The [10-second GIF](../docs/openstudy.gif) links to the longer walkthrough.
