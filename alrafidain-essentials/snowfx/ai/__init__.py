"""RAFIDAIN AI FORENSICS - optional, local, isolated from the classical engines.

Nothing here is imported by ``snowfx.engines`` or ``snowfx.core.engine.REGISTRY``: an AI failure, a missing runtime or
missing weights can therefore never affect classical analysis, and AI output can never be merged into or overwrite a
classical result.
"""
