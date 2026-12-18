from . import DataType, SelfEvaluating


class Boolean(SelfEvaluating):
    TYPENAME = "boolean"
    _instance = {}

    def __new__(cls, val: bool):
        if val not in cls._instance:
            cls._instance[val] = super().__new__(cls)
        return cls._instance[val]
    
    def __init__(self, val: bool):
        if getattr(self, "_initialized", False):
            return
        self._initialized = True
        self.val: bool = val

    def render(self) -> str:
        return "#t" if self.val else "#f"

    @staticmethod
    def predicate(value: DataType):
        return not isinstance(value, Boolean) or value.val

    def __hash__(self):
        return hash(self.val)

    def eqv_key(self):
        return ("bool", self.val)

    def _do_equal(self, other, seen):
        if not isinstance(other, Boolean):
            return False
        return self.eqv_key() == other.eqv_key()
