from pydantic import ValidationError
from app.schemas import ClarityResult

# 1. Valid data works
ok = ClarityResult(is_clear=False, questions=["Which kind of engineer?"])
print(ok)
print(ok.model_dump())

# 2. A clear request: questions defaults to an empty list
print(ClarityResult(is_clear=True))

# 3. Bad data is rejected
try:
    ClarityResult(is_clear="maybe")
except ValidationError as e:
    print("Rejected bad bool:", e.errors()[0]["msg"])

try:
    ClarityResult(is_clear=False, questions=["a", "b", "c", "d"])
except ValidationError as e:
    print("Rejected 4 questions:", e.errors()[0]["msg"])