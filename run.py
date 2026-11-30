import re, subprocess
code = open("app_mucluc.py", encoding="utf-8").read()
open("app_clean.py", "w", encoding="utf-8").write(re.sub(r"^-+", lambda m: " " * len(m.group(0)), code, flags=re.M))
subprocess.run(("streamlit", "run", "app_clean.py"))
