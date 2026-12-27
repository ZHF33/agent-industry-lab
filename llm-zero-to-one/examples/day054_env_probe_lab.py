"""Read-only environment description; never creates environments or installs packages."""
import sys
def describe(executable,prefix,base_prefix):
    for name,value in [("executable",executable),("prefix",prefix),("base_prefix",base_prefix)]:
        if not isinstance(value,str) or not value.strip():raise ValueError(name)
    return {"executable":executable,"prefix":prefix,"base_prefix":base_prefix,"in_venv":prefix!=base_prefix}
def main():
    real=describe(sys.executable,sys.prefix,sys.base_prefix)
    for key,value in real.items():print(key+":",value)
    print("base_example:",describe("C:/demo/python.exe","C:/demo","C:/demo")["in_venv"])
    print("venv_example:",describe("C:/demo/env/Scripts/python.exe","C:/demo/env","C:/demo")["in_venv"])
    try:describe("python","","base")
    except ValueError as error:print("invalid: rejected",error)
if __name__=="__main__":main()
