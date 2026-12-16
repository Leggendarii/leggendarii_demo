"""Compilazione e utilizzo da Python di un modello Simulink C++."""

import ctypes
import hashlib
import json
import math
import os
import re
import shutil
import struct
import subprocess
import sysconfig
import tempfile
import threading
import warnings
from collections.abc import Mapping
from pathlib import Path


_IDENTIFIER = re.compile(r"[A-Za-z_][A-Za-z0-9_]*\Z")
_MEMBER = re.compile(r"[A-Za-z_][A-Za-z0-9_]*(?:\.[A-Za-z_][A-Za-z0-9_]*)*\Z")
_TYPES = {
    "double": (ctypes.c_double, "double", None),
    "float": (ctypes.c_float, "float", None),
    "int32": (ctypes.c_int32, "std::int32_t", (-(2**31), 2**31 - 1)),
    "uint32": (ctypes.c_uint32, "std::uint32_t", (0, 2**32 - 1)),
    "bool": (ctypes.c_bool, "bool", None),
    "int8": (ctypes.c_int8, "std::int8_t", (-(2**7), 2**7 - 1)),
    "uint8": (ctypes.c_uint8, "std::uint8_t", (0, 2**8 - 1)),
    "int16": (ctypes.c_int16, "std::int16_t", (-(2**15), 2**15 - 1)),
    "uint16": (ctypes.c_uint16, "std::uint16_t", (0, 2**16 - 1)),
}
_legacy_in_use = set()
_legacy_lock = threading.Lock()
_SETTERS = {"inputs": "set_", "parameters": "set_", "states": "set_state_"}
_GETTERS = {"outputs": "get_", "states": "get_state_"}


def read_config(path):
    cfg = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(cfg, dict):
        raise ValueError("La configurazione deve essere un oggetto JSON")
    for key in ("source", "class", "dll"):
        if not isinstance(cfg.get(key), str) or not cfg[key]:
            raise ValueError(f"Il campo {key!r} deve essere una stringa non vuota")
    if not _IDENTIFIER.fullmatch(cfg["class"]):
        raise ValueError("Il nome della classe C++ non è valido")
    if "private_access" in cfg and type(cfg["private_access"]) is not bool:
        raise ValueError("Il campo 'private_access' deve essere booleano")
    sample_time = cfg.get("sample_time")
    if sample_time is not None and (isinstance(sample_time, bool) or not isinstance(sample_time, (int, float))
                                    or not math.isfinite(sample_time) or sample_time <= 0):
        raise ValueError("Il campo 'sample_time' deve essere un numero positivo")

    fields = {}
    for group in ("inputs", "outputs", "parameters", "states"):
        entries = cfg.get(group, {} if group == "states" else None)
        if not isinstance(entries, dict):
            raise ValueError(f"Il campo {group!r} deve essere un oggetto")
        fields[group] = {}
        for name, spec in entries.items():
            if not isinstance(name, str) or not _IDENTIFIER.fullmatch(name):
                raise ValueError(f"Nome non valido in {group}: {name!r}")
            if isinstance(spec, str):
                spec = {"member": spec}
            if not isinstance(spec, dict) or set(spec) - {"member", "type", "length"}:
                raise ValueError(f"Specifica non valida per {name!r}")
            member = spec.get("member")
            type_name = spec.get("type", "double")
            length = spec.get("length")
            if not isinstance(member, str) or not _MEMBER.fullmatch(member):
                raise ValueError(f"Membro C++ non valido per {name!r}")
            if not isinstance(type_name, str) or type_name not in _TYPES:
                raise ValueError(f"Tipo non supportato per {name!r}: {type_name!r}")
            if length is not None and (type(length) is not int or length < 1):
                raise ValueError(f"La lunghezza di {name!r} deve essere un intero positivo")
            fields[group][name] = {"member": member, "type": type_name, "length": length}
    overlap = fields["inputs"].keys() & fields["parameters"].keys()
    if overlap:
        raise ValueError(f"Nomi condivisi tra ingressi e parametri: {', '.join(sorted(overlap))}")
    for key in ("sources", "include_dirs"):
        if key in cfg and (not isinstance(cfg[key], list) or
                           any(not isinstance(item, str) or not item for item in cfg[key])):
            raise ValueError(f"Il campo {key!r} deve essere una lista di percorsi")
    return cfg, fields


def _generate_shim(cls, fields, private_access):
    lines = [
        "#include <cmath>",
        "#include <cstddef>",
        "#include <cstdint>",
        "#include <new>",
        "#include <type_traits>",
        '#include "rtwtypes.h"',
    ]
    if private_access:
        lines.append("#define private public")
    lines.append(f'#include "{cls}.h"')
    if private_access:
        lines.append("#undef private")
    lines.append(f"using Model = {cls};")
    for entries in fields.values():
        for spec in entries.values():
            member = spec["member"]
            expression = f"((Model*)nullptr)->{member}"
            if spec["length"] is not None:
                lines.append(
                    f'static_assert(std::extent<decltype({expression})>::value == {spec["length"]}, '
                    f'"Dimensione errata: {member}");'
                )
                expression += "[0]"
            cpp_type = _TYPES[spec["type"]][1]
            lines.append(
                f'static_assert(std::is_same<typename std::remove_cv<typename '
                f'std::remove_reference<decltype({expression})>::type>::type, {cpp_type}>::value, '
                f'"Tipo errato: {member}");'
            )
    # Copia dei parametri mappati, ripristinata dopo il reset per non perdere la taratura.
    parameters = list(fields["parameters"].values())
    lines.append("struct Params {")
    save, restore = [], []
    for n, spec in enumerate(parameters):
        cpp_type = _TYPES[spec["type"]][1]
        member = spec["member"]
        if spec["length"] is None:
            lines.append(f"  {cpp_type} p{n};")
            save.append(f"p.p{n} = m->{member};")
            restore.append(f"m->{member} = p.p{n};")
        else:
            lines.append(f"  {cpp_type} p{n}[{spec['length']}];")
            save.append(f"for (std::size_t i = 0; i < {spec['length']}; ++i) p.p{n}[i] = m->{member}[i];")
            restore.append(f"for (std::size_t i = 0; i < {spec['length']}; ++i) m->{member}[i] = p.p{n}[i];")
    lines += [
        "};",
        f"static void save_parameters(Model* m, Params& p) {{ (void)m; (void)p; {' '.join(save)} }}",
        f"static void restore_parameters(Model* m, const Params& p) {{ (void)m; (void)p; {' '.join(restore)} }}",
        'extern "C" {',
        "#define API __declspec(dllexport)",
        "API Model* model_create() { return new (std::nothrow) Model(); }",
        "API void model_destroy(Model* m) { delete m; }",
        "API void model_initialize(Model* m) { m->initialize(); }",
        "API void model_step(Model* m) { m->step(); }",
        "API void model_terminate(Model* m) { m->terminate(); }",
        # terminate + ricostruzione + initialize: riporta stati, ingressi e uscite alle condizioni iniziali.
        "API void model_reset(Model* m, int keep_parameters) {",
        "  Params p = Params();",
        "  if (keep_parameters) save_parameters(m, p);",
        "  m->terminate();",
        "  m->~Model();",
        "  new (m) Model();",
        "  if (keep_parameters) restore_parameters(m, p);",
        "  m->initialize();",
        "}",
    ]
    for prefix, group in (("set_", "inputs"), ("set_", "parameters"), ("set_state_", "states")):
        for name, spec in fields[group].items():
            cpp_type = _TYPES[spec["type"]][1]
            index_arg = ", std::size_t i" if spec["length"] is not None else ""
            index = "[i]" if spec["length"] is not None else ""
            lines.append(
                f"API void {prefix}{name}(Model* m{index_arg}, {cpp_type} v) "
                f"{{ m->{spec['member']}{index} = v; }}"
            )
    for prefix, group in (("get_", "outputs"), ("get_state_", "states")):
        for name, spec in fields[group].items():
            cpp_type = _TYPES[spec["type"]][1]
            index_arg = ", std::size_t i" if spec["length"] is not None else ""
            index = "[i]" if spec["length"] is not None else ""
            lines.append(
                f"API {cpp_type} {prefix}{name}(Model* m{index_arg}) "
                f"{{ return m->{spec['member']}{index}; }}"
            )
    return "\n".join(lines + ["}", ""])


def _compiler(src, compiler):
    if compiler is not None:
        candidates = [os.fspath(compiler)]
    else:
        candidates = []
        if os.environ.get("CXX"):
            candidates.append(os.environ["CXX"])
        setup = src / "setup_mingw.bat"
        if setup.is_file():
            match = re.search(r'(?im)^\s*@?set\s+"?MINGW_ROOT=([^"\r\n]+)', setup.read_text())
            if match:
                candidates.append(str(Path(os.path.expandvars(match.group(1))) / "g++.exe"))
        candidates.append("g++")
    for candidate in candidates:
        executable = shutil.which(candidate)
        if executable:
            target = subprocess.run([executable, "-dumpmachine"], check=True, capture_output=True, text=True).stdout.strip()
            bits = struct.calcsize("P") * 8
            platform = sysconfig.get_platform()
            if (bits == 64 and not target.startswith(("x86_64", "aarch64"))) or (
                bits == 32 and not re.match(r"i[3-6]86", target)
            ) or (platform == "win-amd64" and not target.startswith("x86_64")) or (
                platform == "win-arm64" and not target.startswith("aarch64")
            ):
                raise RuntimeError(f"Architettura compilatore {target!r} incompatibile con Python a {bits} bit")
            return Path(executable).resolve(), target
    raise FileNotFoundError("Compilatore g++ non trovato; specificare compiler= o configurare MinGW")


def build_dll(cfg, fields, folder, compiler=None, force=False):
    src = folder / cfg["source"]
    dll = folder / cfg["dll"]
    if not src.is_dir():
        raise FileNotFoundError(f"Cartella dei sorgenti non trovata: {src}")
    compiler_path, target = _compiler(src, compiler)
    if "sources" in cfg:
        sources = [src / item for item in cfg["sources"]]
    else:
        sources = sorted(p for p in src.glob("*.cpp") if p.name != "ert_main.cpp")
    if not sources or any(not p.is_file() for p in sources):
        raise FileNotFoundError("Sorgenti C++ mancanti o non trovati nella configurazione")
    include_dirs = [src] + [folder / item for item in cfg.get("include_dirs", [])]
    if any(not p.is_dir() for p in include_dirs):
        raise FileNotFoundError("Una cartella include configurata non esiste")
    shim = _generate_shim(cfg["class"], fields, cfg.get("private_access", True))
    fingerprint = hashlib.sha256()
    fingerprint.update(json.dumps({
        "shim": shim,
        "compiler": str(compiler_path),
        "compiler_mtime_ns": compiler_path.stat().st_mtime_ns,
        "target": target,
        "flags": ["-std=c++11", "-shared", "-O2", "-static"],
        "sources": [str(p.resolve()) for p in sources],
        "include_dirs": [str(p.resolve()) for p in include_dirs],
    }, sort_keys=True).encode("utf-8"))
    dependencies = set(sources)
    for directory in include_dirs:
        dependencies.update(p for p in directory.rglob("*") if p.is_file() and p.suffix.lower() in (".h", ".hpp", ".hxx", ".inc"))
    for path in sorted(dependencies):
        fingerprint.update(str(path.resolve()).encode("utf-8"))
        fingerprint.update(path.read_bytes())
    digest = fingerprint.hexdigest()
    stamp = dll.with_name(dll.name + ".build.json")
    if not force and dll.is_file() and stamp.is_file():
        metadata = json.loads(stamp.read_text(encoding="utf-8"))
        if metadata.get("fingerprint") == digest and metadata.get("dll_sha256") == hashlib.sha256(dll.read_bytes()).hexdigest():
            return
    dll.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="simulink-build-", dir=dll.parent) as temp:
        temp = Path(temp)
        shim_file = temp / "wrapper.cpp"
        shim_file.write_text(shim, encoding="utf-8")
        output = temp / dll.name
        command = [str(compiler_path), "-std=c++11", "-shared", "-O2"]
        command += [f"-I{directory}" for directory in include_dirs]
        command += [str(shim_file), *(str(p) for p in sources), "-static", "-o", str(output)]
        env = os.environ.copy()
        env["PATH"] = str(compiler_path.parent) + os.pathsep + env.get("PATH", "")
        try:
            subprocess.run(command, check=True, env=env, capture_output=True, text=True)
        except subprocess.CalledProcessError as exc:
            raise RuntimeError(f"Compilazione DLL fallita:\n{exc.stderr}") from exc
        os.replace(output, dll)
    stamp.write_text(json.dumps({"fingerprint": digest, "dll_sha256": hashlib.sha256(dll.read_bytes()).hexdigest()}), encoding="utf-8")


def _convert_value(value, spec, name):
    type_name = spec["type"]
    bounds = _TYPES[type_name][2]
    if bounds is not None:
        if type(value) is not int or not bounds[0] <= value <= bounds[1]:
            raise ValueError(f"{name!r} richiede un intero {type_name} nell'intervallo {bounds}")
    elif type_name == "bool":
        if type(value) is not bool:
            raise ValueError(f"{name!r} richiede un valore bool")
    elif isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(f"{name!r} richiede un numero reale")
    else:
        try:
            value = float(value)
        except OverflowError as exc:
            raise ValueError(f"{name!r} non è rappresentabile come {type_name}") from exc
        if type_name == "float" and math.isfinite(value) and not math.isfinite(ctypes.c_float(value).value):
            raise ValueError(f"{name!r} non è rappresentabile come float")
    return value


class WrappingDLL:
    def __init__(self, config, *, build="auto", compiler=None):
        if build != "auto" and type(build) is not bool:
            raise ValueError("build deve essere 'auto', True o False")
        config = Path(config).resolve()
        cfg, self._fields = read_config(config)
        self.inputs = self._fields["inputs"]
        self.outputs = self._fields["outputs"]
        self.parameters = self._fields["parameters"]
        self.states = self._fields["states"]
        self.sample_time = cfg.get("sample_time")
        self._closed = True
        self._instance = None
        self._legacy_key = None
        dll_path = (config.parent / cfg["dll"]).resolve()
        source = config.parent / cfg["source"]
        if build is True or (build == "auto" and source.is_dir()):
            build_dll(cfg, self._fields, config.parent, compiler, force=build is True)
        if not dll_path.is_file():
            raise FileNotFoundError(f"DLL non trovata: {dll_path}")
        self.dll = ctypes.CDLL(str(dll_path))
        self._legacy = not hasattr(self.dll, "model_create")
        if self._legacy:
            if any(s["type"] != "double" or s["length"] is not None
                   for entries in self._fields.values() for s in entries.values()):
                raise ValueError("La DLL precedente supporta solo valori double scalari")
            self._legacy_key = os.path.normcase(str(dll_path))
            warnings.warn("DLL precedente: lo stato è condiviso e potrebbe non essere azzerato tra utilizzi", RuntimeWarning, stacklevel=2)
        self._configure_functions()
        if self._legacy:
            with _legacy_lock:
                if self._legacy_key in _legacy_in_use:
                    raise RuntimeError("La DLL precedente consente una sola istanza attiva per processo")
                _legacy_in_use.add(self._legacy_key)
        else:
            self._instance = self.dll.model_create()
            if not self._instance:
                raise MemoryError("Impossibile creare l'istanza del modello")
        try:
            self.dll.model_initialize(*self._model_args())
        except BaseException:
            if self._legacy:
                with _legacy_lock:
                    _legacy_in_use.remove(self._legacy_key)
            else:
                self.dll.model_destroy(self._instance)
            raise
        self._closed = False

    def _configure_functions(self):
        model_args = [] if self._legacy else [ctypes.c_void_p]
        if not self._legacy:
            self.dll.model_create.argtypes = []
            self.dll.model_create.restype = ctypes.c_void_p
            self.dll.model_destroy.argtypes = [ctypes.c_void_p]
            self.dll.model_destroy.restype = None
        for name in ("model_initialize", "model_step", "model_terminate"):
            function = getattr(self.dll, name)
            function.argtypes = model_args
            function.restype = None
        # Le DLL precedenti possono non esportare model_reset: reset() lo segnala all'utilizzo.
        self._can_reset = hasattr(self.dll, "model_reset")
        if self._can_reset:
            self.dll.model_reset.argtypes = model_args + [ctypes.c_int]
            self.dll.model_reset.restype = None
        for group, prefix in _SETTERS.items():
            for name, spec in self._fields[group].items():
                function = self._symbol(f"{prefix}{name}")
                function.argtypes = model_args + ([ctypes.c_size_t] if spec["length"] is not None else []) + [_TYPES[spec["type"]][0]]
                function.restype = None
        for group, prefix in _GETTERS.items():
            for name, spec in self._fields[group].items():
                function = self._symbol(f"{prefix}{name}")
                function.argtypes = model_args + ([ctypes.c_size_t] if spec["length"] is not None else [])
                function.restype = _TYPES[spec["type"]][0]

    def _symbol(self, name):
        try:
            return getattr(self.dll, name)
        except AttributeError:
            raise ValueError(f"La DLL non esporta {name!r}: ricompilare o aggiornare il mapping") from None

    def _model_args(self):
        return () if self._legacy else (self._instance,)

    def _require_open(self):
        if self._closed:
            raise RuntimeError("Il modello è già stato terminato")

    def _prepare(self, name, value, group):
        if name not in self._fields[group]:
            raise ValueError(f"Nome sconosciuto in {group}: {name!r}")
        spec = self._fields[group][name]
        if spec["length"] is None:
            return [_convert_value(value, spec, name)]
        if not isinstance(value, (list, tuple)) or len(value) != spec["length"]:
            raise ValueError(f"{name!r} richiede una lista o tupla di {spec['length']} elementi")
        return [_convert_value(item, spec, name) for item in value]

    def _set(self, name, values, group):
        function = getattr(self.dll, f"{_SETTERS[group]}{name}")
        if self._fields[group][name]["length"] is None:
            function(*self._model_args(), values[0])
        else:
            for index, value in enumerate(values):
                function(*self._model_args(), index, value)

    def _get(self, name, group):
        spec = self._fields[group][name]
        getter = getattr(self.dll, f"{_GETTERS[group]}{name}")
        if spec["length"] is None:
            return getter(*self._model_args())
        return [getter(*self._model_args(), i) for i in range(spec["length"])]

    def set_parameter(self, name, value):
        self._require_open()
        self._set(name, self._prepare(name, value, "parameters"), "parameters")

    def reset(self, *, keep_parameters=True):
        """Riporta il modello alle condizioni iniziali (stati, ingressi, uscite).

        Esegue terminate, ricostruzione dell'istanza e initialize. Con
        keep_parameters=True i parametri mappati mantengono il valore impostato;
        altrimenti tornano ai valori predefiniti del codice generato.
        """
        self._require_open()
        if type(keep_parameters) is not bool:
            raise ValueError("keep_parameters deve essere booleano")
        if not self._can_reset:
            raise NotImplementedError("La DLL non esporta model_reset: ricompilare per usare reset()")
        self.dll.model_reset(*self._model_args(), int(keep_parameters))

    def get_state(self):
        """Restituisce una copia degli stati mappati in 'states'."""
        self._require_open()
        return {name: self._get(name, "states") for name in self._fields["states"]}

    def set_state(self, values):
        """Imposta tutti o alcuni stati mappati; la validazione precede ogni scrittura."""
        self._require_open()
        if not isinstance(values, Mapping):
            raise ValueError("Gli stati devono essere una mappatura")
        prepared = {name: self._prepare(name, value, "states") for name, value in values.items()}
        for name, converted in prepared.items():
            self._set(name, converted, "states")

    def __call__(self, values=None, /, **inputs):
        self._require_open()
        if values is not None:
            if not isinstance(values, Mapping):
                raise ValueError("Gli ingressi posizionali devono essere una mappatura")
            overlap = values.keys() & inputs.keys()
            if overlap:
                raise ValueError(f"Ingressi specificati più volte: {', '.join(sorted(overlap))}")
            inputs = {**values, **inputs}
        prepared = {name: self._prepare(name, value, "inputs") for name, value in inputs.items()}
        for name, values in prepared.items():
            self._set(name, values, "inputs")
        self.dll.model_step(*self._model_args())
        return {name: self._get(name, "outputs") for name in self.outputs}

    def terminate(self):
        if not self._closed:
            try:
                self.dll.model_terminate(*self._model_args())
            finally:
                if self._legacy:
                    with _legacy_lock:
                        _legacy_in_use.remove(self._legacy_key)
                else:
                    self.dll.model_destroy(self._instance)
                self._closed = True

    def __enter__(self):
        self._require_open()
        return self

    def __exit__(self, _exc_type, _exc_value, _traceback):
        self.terminate()
