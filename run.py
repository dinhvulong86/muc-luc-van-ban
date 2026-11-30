import re
code = open("app_mucluc.py", encoding="utf-8").read()
exec(re.sub(r"^-+", lambda m: " " * len(m.group(0)), code, flags=re.M))
