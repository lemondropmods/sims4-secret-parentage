import compileall, os, zipfile

SRC = "src"
OUT = os.path.expanduser("~/Documents/Electronic Arts/The Sims 4/Mods/SecretParentage.ts4script")

compileall.compile_dir(SRC, legacy=True, force=True, quiet=1)
with zipfile.ZipFile(OUT, "w") as z:
    for f in os.listdir(SRC):
        if f.endswith(".pyc"):
            z.write(os.path.join(SRC, f), f)
print("Built:", OUT)
