"""Synthetic assertion exercise; no environment/network/files or external services."""
def safe_square(value):
    if type(value) is not int or not 0<=value<=10:
        raise ValueError("bounded integer required")
    result=value*value
    assert result>=0,"square invariant"
    return result

def expect_square(actual,expected):
    assert actual==expected,"square mismatch"

def main():
    print("assertions_enabled:",__debug__)
    print("square:",safe_square(3))
    try:expect_square(8,9)
    except AssertionError as error:print("assertion: rejected",error)
    else:print("assertion: not_checked")
    try:safe_square(True)
    except ValueError as error:print("input: rejected",error)

if __name__=="__main__":main()
