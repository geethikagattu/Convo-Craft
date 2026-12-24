import ast
import operator
from datetime import datetime, timezone
from typing import Any, Callable


class ToolError(ValueError):
    pass


class ToolRegistry:
    def __init__(self) -> None:
        self._tools: dict[str, Callable[..., Any]] = {
            "utc_time": self.utc_time,
            "calculator": self.calculator,
            "word_count": self.word_count,
        }

    @property
    def names(self) -> tuple[str, ...]:
        return tuple(sorted(self._tools))

    def call(self, name: str, **arguments: Any) -> Any:
        if name not in self._tools:
            raise ToolError(f"Unknown tool: {name}")
        return self._tools[name](**arguments)

    @staticmethod
    def utc_time() -> str:
        return datetime.now(timezone.utc).isoformat()

    @staticmethod
    def calculator(expression: str) -> float:
        allowed = {
            ast.Add: operator.add,
            ast.Sub: operator.sub,
            ast.Mult: operator.mul,
            ast.Div: operator.truediv,
        }

        def evaluate(node: ast.AST) -> float:
            if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)):
                return float(node.value)
            if isinstance(node, ast.BinOp) and type(node.op) in allowed:
                return allowed[type(node.op)](evaluate(node.left), evaluate(node.right))
            raise ToolError("Calculator accepts numbers and +, -, *, / only")

        try:
            tree = ast.parse(expression, mode="eval")
            return evaluate(tree.body)
        except (SyntaxError, ZeroDivisionError) as exc:
            raise ToolError(str(exc)) from exc

    @staticmethod
    def word_count(text: str) -> int:
        return len(text.split())
