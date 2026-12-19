"""Modelo falso: devuelve respuestas fijas y cuenta las llamadas. Las pruebas del grafo no usan internet."""
import json

from langchain_core.messages import AIMessage


class FakeLLM:
    def __init__(self, extraccion, tools=(), para="<correo_1>", cuerpo="Hola, con gusto la hacemos.", falla=False):
        self.extraccion, self.tools, self.para, self.cuerpo, self.falla = extraccion, list(tools), para, cuerpo, falla
        self.calls, self.prompts, self._elige = [], [], False

    def bind_tools(self, tools):
        otro = FakeLLM.__new__(FakeLLM); otro.__dict__ = {**self.__dict__, "_elige": True}
        return otro

    def invoke(self, prompt, config=None):
        self.calls.append(1); self.prompts.append(str(prompt))
        if self.falla:
            raise TimeoutError("429")
        if self._elige:
            return AIMessage("", tool_calls=[{"name": n, "args": a, "id": str(i)} for i, (n, a) in enumerate(self.tools)])
        return AIMessage(json.dumps(self.extraccion if "TAREA: EXTRAER" in str(prompt) else {"para": self.para, "cuerpo": self.cuerpo}))
