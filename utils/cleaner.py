"""
Post-procesamiento inteligente de texto OCR para CÓDIGO FUENTE.

Optimizado para transcripción de: C#, HTML, CSHTML, JavaScript, CSS, JSON, XML.

Corrige errores sistemáticos del OCR en contexto de código:
- Operadores y puntuación de programación (==, !=, =>, <=, &&, ||, etc.)
- Llaves, corchetes, paréntesis confundidos
- Punto y coma (;) confundido con : o ,
- Ángulos (<>) en genéricos y HTML tags
- Strings/comillas mangled
- Espaciado alrededor de operadores
- Palabras clave de C#/JS/HTML corrompidas
- Líneas duplicadas consecutivas
"""

import re
from difflib import SequenceMatcher


# ═══════════════════════════════════════════════════════════════
# KEYWORDS — para corrección contextual de typos en palabras clave
# ═══════════════════════════════════════════════════════════════

_CSHARP_KEYWORDS = {
    'abstract', 'as', 'base', 'bool', 'break', 'byte', 'case', 'catch',
    'char', 'checked', 'class', 'const', 'continue', 'decimal', 'default',
    'delegate', 'do', 'double', 'else', 'enum', 'event', 'explicit',
    'extern', 'false', 'finally', 'fixed', 'float', 'for', 'foreach',
    'goto', 'if', 'implicit', 'in', 'int', 'interface', 'internal', 'is',
    'lock', 'long', 'namespace', 'new', 'null', 'object', 'operator',
    'out', 'override', 'params', 'private', 'protected', 'public',
    'readonly', 'ref', 'return', 'sbyte', 'sealed', 'short', 'sizeof',
    'stackalloc', 'static', 'string', 'struct', 'switch', 'this', 'throw',
    'true', 'try', 'typeof', 'uint', 'ulong', 'unchecked', 'unsafe',
    'ushort', 'using', 'var', 'virtual', 'void', 'volatile', 'while',
    'async', 'await', 'dynamic', 'get', 'set', 'value', 'yield',
    'partial', 'where', 'select', 'from', 'orderby', 'group', 'into',
    'join', 'let', 'on', 'equals', 'ascending', 'descending',
    'record', 'init', 'required', 'global', 'nameof', 'with',
    # Tipos comunes
    'List', 'Dictionary', 'IEnumerable', 'Task', 'Action', 'Func',
    'HttpClient', 'HttpContext', 'ILogger', 'IConfiguration',
    'DbContext', 'IServiceCollection', 'IApplicationBuilder',
    'ViewResult', 'ActionResult', 'IActionResult', 'JsonResult',
    'Controller', 'ControllerBase', 'ApiController',
    'StringBuilder', 'DateTime', 'TimeSpan', 'Guid', 'Exception',
    'Console', 'String', 'Math', 'Convert', 'Enumerable',
}

_JS_KEYWORDS = {
    'const', 'let', 'var', 'function', 'return', 'if', 'else', 'for',
    'while', 'do', 'switch', 'case', 'break', 'continue', 'class',
    'extends', 'constructor', 'new', 'this', 'super', 'import', 'export',
    'default', 'from', 'async', 'await', 'try', 'catch', 'finally',
    'throw', 'typeof', 'instanceof', 'in', 'of', 'true', 'false', 'null',
    'undefined', 'void', 'delete', 'yield', 'static', 'get', 'set',
    'console', 'document', 'window', 'fetch', 'Promise', 'Array',
    'Object', 'JSON', 'Math', 'Date', 'RegExp', 'Map', 'Set',
    'addEventListener', 'querySelector', 'getElementById', 'innerHTML',
    'createElement', 'appendChild', 'className', 'textContent',
}

_HTML_KEYWORDS = {
    'div', 'span', 'input', 'button', 'form', 'table', 'thead', 'tbody',
    'tr', 'td', 'th', 'ul', 'ol', 'li', 'a', 'p', 'h1', 'h2', 'h3',
    'h4', 'h5', 'h6', 'img', 'link', 'meta', 'script', 'style', 'head',
    'body', 'html', 'section', 'article', 'nav', 'header', 'footer',
    'main', 'aside', 'label', 'select', 'option', 'textarea', 'iframe',
    'class', 'id', 'href', 'src', 'type', 'value', 'name', 'action',
    'method', 'placeholder', 'onclick', 'onchange', 'onsubmit',
    'disabled', 'readonly', 'required', 'checked', 'selected',
    'data-', 'aria-', 'role', 'tabindex', 'title', 'alt',
    # Razor / CSHTML
    'model', 'Html', 'Url', 'ViewBag', 'ViewData', 'TempData',
    'RenderBody', 'RenderSection', 'RenderPartial', 'Layout',
    'foreach', 'using', 'namespace', 'inject',
}

_SQL_KEYWORDS = {
    'SELECT', 'INSERT', 'UPDATE', 'DELETE', 'FROM', 'WHERE', 'AND', 'OR',
    'NOT', 'IN', 'JOIN', 'LEFT', 'RIGHT', 'INNER', 'OUTER', 'ON', 'GROUP',
    'BY', 'ORDER', 'HAVING', 'LIMIT', 'OFFSET', 'UNION', 'ALL', 'EXISTS',
    'LIKE', 'ILIKE', 'BETWEEN', 'NULL', 'IS', 'AS', 'DISTINCT', 'COUNT',
    'SUM', 'AVG', 'MIN', 'MAX', 'CAST', 'COALESCE', 'CASE', 'WHEN', 'THEN',
    'ELSE', 'END', 'CREATE', 'TABLE', 'DROP', 'ALTER', 'INDEX', 'VIEW',
    'PROCEDURE', 'FUNCTION', 'TRIGGER', 'DECLARE', 'BEGIN', 'RETURN',
    'RETURNING', 'RETURNS', 'LANGUAGE', 'VOLATILE', 'STABLE', 'IMMUTABLE',
    'SECURITY', 'DEFINER', 'INVOKER', 'REPLACING', 'INTO', 'VALUES',
    'SET', 'DEFAULT', 'CONSTRAINT', 'PRIMARY', 'KEY', 'FOREIGN',
    'REFERENCES', 'CHECK', 'UNIQUE', 'TEMPORARY', 'UUID', 'TEXT', 'VARCHAR',
    'INTEGER', 'BIGINT', 'BOOLEAN', 'TIMESTAMP', 'TIMESTAMPTZ', 'DATE',
    'JSON', 'JSONB', 'NUMERIC', 'DECIMAL', 'SERIAL', 'BIGSERIAL',
    'LOOP', 'WHILE', 'FOR', 'IF', 'ELSIF', 'PERFORM', 'RAISE', 'NOTICE',
    'json_build_object', 'jsonb_build_object', 'json_agg', 'jsonb_agg',
    'coalesce', 'now', 'count', 'sum', 'min', 'max', 'avg',
}

_ALL_KEYWORDS = _CSHARP_KEYWORDS | _JS_KEYWORDS | _HTML_KEYWORDS | _SQL_KEYWORDS


# ═══════════════════════════════════════════════════════════════
# CORRECTORES DE LÍNEA — orden importa
# ═══════════════════════════════════════════════════════════════

def _fix_operators(line: str) -> str:
    """Corrige operadores de programación que el OCR rompe.
    
    Ej: '= =' → '==',  '! =' → '!=',  '= >' → '=>'
        '& &' → '&&',  '| |' → '||'
        '< =' → '<=',  '> =' → '>='
    """
    # Operadores dobles separados por espacio
    line = re.sub(r'= =', '==', line)
    line = re.sub(r'! =', '!=', line)
    line = re.sub(r'= >', '=>', line)
    line = re.sub(r'& &', '&&', line)
    line = re.sub(r'\| \|', '||', line)
    line = re.sub(r'< =', '<=', line)
    line = re.sub(r'> =', '>=', line)
    
    # SQL Operators
    line = re.sub(r':\s*=', ':=', line)
    line = re.sub(r':\s*:', '::', line)
    line = re.sub(r'-\s*>\s*>\s*', '->>', line)
    line = re.sub(r'-\s*>\s*', '->', line)
    # Comentarios SQL/JS: - - → -- o / / → //
    line = re.sub(r'-\s+-', '--', line)
    line = re.sub(r'/\s+/', '//', line)

    # Asegurar espacio despues de operadores compuestos cuando hay un operando
    line = re.sub(r'(>=|<=|==|!=|=>)(?=[^\s=\)\],;])', r'\1 ', line)
    
    # Quitar espacio ANTES y DESPUÉS de :: en SQL (cast)
    line = re.sub(r'\s*::\s*(\w+)', r'::\1', line)
    
    line = re.sub(r'\+ =', '+=', line)
    line = re.sub(r'- =', '-=', line)
    line = re.sub(r'\* =', '*=', line)
    line = re.sub(r'/ =', '/=', line)
    # Null coalescing: ? ? → ??   ? . → ?.
    line = re.sub(r'\? \?', '??', line)
    line = re.sub(r'\? \.', '?.', line)
    # Asteriscos separados
    line = re.sub(r'\* \*', '**', line)
    return line


def _fix_underscores(line: str) -> str:
    """Corrige guiones bajos que el OCR lee como espacios en identificadores.
    
    Ej: 'conversation uuid' → 'conversation_uuid'
        'json build object' → 'json_build_object'
        'created at' → 'created_at'
    """
    # Sufijos y prefijos comunes en código (C#, JS, SQL) que suelen llevar guion bajo
    common_parts = {
        'uuid', 'id', 'type', 'name', 'at', 'date', 'time', 'count', 'size',
        'init', 'start', 'end', 'min', 'max', 'avg', 'sum', 'group', 'key',
        'value', 'item', 'list', 'arr', 'obj', 'param', 'result', 'status',
        'code', 'file', 'path', 'url', 'uri', 'user', 'message', 'token',
        'school', 'staff', 'student', 'class', 'method', 'func', 'prop',
        'field', 'build', 'object', 'array', 'json', 'jsonb', 'agg', 'pk', 'fk',
        'created', 'updated', 'deleted', 'is', 'has', 'can', 'should', 'via',
        'source', 'target', 'dest', 'ref', 'config', 'settings', 'profile',
    }

    def join_underscore(m):
        w1, w2 = m.group(1), m.group(2)
        # Si ambas son minúsculas
        # Casos especiales de SQL (unir siempre si son concatenaciones comunes)
        sql_chains = {('json', 'build'), ('build', 'object'), ('jsonb', 'build'), 
                      ('json', 'agg'), ('jsonb', 'agg'), ('order', 'by'), ('group', 'by')}
        
        if (w1.lower(), w2.lower()) in sql_chains:
            return f"{w1}_{w2}"

        if w1.lower() in common_parts or w2.lower() in common_parts:
            # Evitar unir keywords de lenguaje que deben estar separadas
            if w1.lower() in {'return', 'new', 'var', 'let', 'const', 'await', 'async', 'if', 'else', 'for', 'case', 'from', 'where', 'select'}:
                # Excepción: 'from' y 'where' pueden ir seguidos de algo, pero no unidos por _ usualmente
                return m.group(0)
            return f"{w1}_{w2}"
        return m.group(0)

    # Buscar dos palabras separadas por espacio que parezcan identificadores
    # Intentar 3 pasadas para manejar triple_underscore_name
    # Permitimos guiones bajos ya existentes para unir cadenas más largas
    for _ in range(3):
        line = re.sub(r'\b([a-z][a-z0-9_]*)\s+([a-z][a-z0-9_]*)\b', join_underscore, line)
    
    return line


def _fix_brackets(line: str) -> str:
    """Corrige espacios incorrectos alrededor de llaves/corchetes/paréntesis.
    
    El OCR a veces agrega espacios dentro de brackets.
    Ej: '( int x )' - no corregimos esto genéricamente porque puede ser intencional.
    
    Pero sí corregimos:
    - '{ {' → '{{'  (interpolación C# o Razor)
    - '} }' → '}}'
    """
    line = re.sub(r'\{ \{', '{{', line)
    line = re.sub(r'\} \}', '}}', line)
    return line


def _fix_semicolons(line: str) -> str:
    """Corrige punto y coma que el OCR confunde.
    
    Ej: Al final de una línea de código, ':' probablemente debería ser ';'
        Pero NO en contextos como 'case X:' o 'class X:' o selectores CSS
    """
    # Semicolon con espacio antes al final: ' ;' → ';'
    line = re.sub(r'\s+;$', ';', line)
    line = re.sub(r'\s+;\s*$', ';', line)
    return line


def _fix_angle_brackets(line: str) -> str:
    """Corrige angle brackets en genéricos C# y tags HTML.
    
    Ej: 'List < string >' → 'List<string>'
        '< div class' → '<div class'
    """
    # Genéricos C#: Type < Type > → Type<Type>
    line = re.sub(
        r'(\b\w+)\s*<\s+(\w+)\s*>',
        r'\1<\2>',
        line
    )
    # Genéricos anidados: Dict < string, List < int > >
    line = re.sub(
        r'(\b\w+)\s*<\s+(\w+)\s*,\s*(\w+)\s*<\s*(\w+)\s*>\s*>',
        r'\1<\2, \3<\4>>',
        line
    )
    # HTML tags con espacio: < div → <div,  < / div > → </div>
    line = re.sub(r'<\s*/\s*(\w+)\s*>', r'</\1>', line)  # </ div > → </div>
    line = re.sub(r'<\s+(/?\s*\w+)', r'<\1', line)
    line = re.sub(r'(\w+)\s+>', lambda m: m.group(1) + '>'
                  if m.group(1).lower() in _HTML_KEYWORDS or m.group(1)[0].isupper()
                  else m.group(0), line)
    # Self-closing: / > → />
    line = re.sub(r'\s*/\s*>', '/>', line)
    return line


def _fix_string_quotes(line: str) -> str:
    """Corrige comillas rotas por el OCR.
    
    Ej: '' text '' → simple quotes (dejar como está, son válidas en C#)
        Pero ' ' (comilla + espacio + comilla) al inicio/fin de string → corregir
    """
    # Comillas dobles con espacio interno al inicio: " text → "text  
    # Solo si parece código (no corregir prosa)

    # Corregir espacios dentro de comillas simples (común en SQL)
    # Ej: ' conversation_uuid ' -> 'conversation_uuid'
    line = re.sub(r"'\s+([^']+)\s+'", r"'\1'", line)

    # $ " → $" (interpolación C#)
    line = re.sub(r'\$\s+"', '$"', line)
    # @ " → @" (verbatim string C#)
    line = re.sub(r'@\s+"', '@"', line)
    return line


def _fix_dot_access(line: str) -> str:
    """Corrige acceso a miembros separado por espacio.
    
    Ej: 'Console .WriteLine' → 'Console.WriteLine'
        'this .Name' → 'this.Name'
        'model .Property' → 'model.Property'
        'document .getElementById' → 'document.getElementById'
    """
    # palabra . PascalCase o camelCase  →  palabra.method
    line = re.sub(r'(\w)\s+\.\s*([A-Za-z]\w)', r'\1.\2', line)
    # palabra. metodo (punto pegado pero espacio despues)
    line = re.sub(r'(\w)\.\s+([A-Za-z]\w)', r'\1.\2', line)
    return line


def _fix_razor_syntax(line: str) -> str:
    """Corrige sintaxis Razor/CSHTML rota.
    
    Ej: '@ model' → '@model',  '@ foreach' → '@foreach'
        '@Html .Raw' → '@Html.Raw'
        '@ {' → '@{'
    """
    # @ seguido de espacio y keyword conocido
    razor_keywords = {'model', 'page', 'using', 'inject', 'section',
                      'foreach', 'for', 'if', 'else', 'switch', 'while',
                      'Html', 'Url', 'ViewBag', 'ViewData', 'TempData',
                      'await', 'functions', 'code', 'implements', 'inherits',
                      'addTagHelper', 'removeTagHelper', 'tagHelperPrefix'}
    
    for kw in razor_keywords:
        line = re.sub(rf'@\s+{kw}\b', f'@{kw}', line)
    
    # @{ con espacio: '@ {' → '@{'
    line = re.sub(r'@\s+\{', '@{', line)
    return line


def _fix_css_syntax(line: str) -> str:
    """Corrige patrones CSS comunes rotos por OCR.
    
    Ej: '# header' → '#header',  '. active' → '.active'
        'font- size' → 'font-size'
    """
    # Selectores CSS: # seguido de espacio y palabra → #word
    # Solo si parece CSS (línea corta, sin mucho contexto de código)
    line = re.sub(r'#\s+([a-zA-Z][\w-]*)\s*\{', r'#\1 {', line)
    # Selector de clase: . palabra { → .palabra {
    line = re.sub(r'\.\s+([a-zA-Z][\w-]*)\s*\{', r'.\1 {', line)
    
    # Propiedades CSS con guion roto: 'font- size' → 'font-size'
    css_prefixes = ('font', 'text', 'line', 'border', 'margin', 'padding',
                    'background', 'list', 'box', 'overflow', 'max', 'min',
                    'grid', 'flex', 'align', 'justify', 'object', 'word',
                    'white', 'z', 'column', 'row', 'gap', 'transition',
                    'animation', 'transform', 'pointer', 'user', 'scroll')
    for prefix in css_prefixes:
        line = re.sub(rf'\b{prefix}-\s+(\w)', rf'{prefix}-\1', line)
        line = re.sub(rf'\b{prefix}\s+-\s*(\w)', rf'{prefix}-\1', line)
    
    return line


def _fix_common_ocr_code_chars(line: str) -> str:
    """Corrige caracteres típicamente confundidos por OCR en código.
    
    Reglas conservadoras (solo aplica en contextos seguros):
    - 'O' → '0' cuando está entre dígitos
    - 'l' → '1' cuando está entre dígitos  
    - 'I' → '1' cuando está entre dígitos y no es palabra
    """
    # O entre dígitos: '1O0' → '100', '2O' → '20'
    line = re.sub(r'(\d)O(\d)', r'\g<1>0\2', line)
    line = re.sub(r'(\d)O\b', r'\g<1>0', line)
    line = re.sub(r'\bO(\d)', r'0\1', line)
    
    # l minúscula entre dígitos: '1l0' → '110'
    line = re.sub(r'(\d)l(\d)', r'\g<1>1\2', line)
    
    # Typos comunes en OCR de código detectados en ejemplos reales
    # bv -> by (muy común en 'order by', 'group by')
    line = re.sub(r'\bbv\b', 'by', line)
    # tvpe -> type
    line = re.sub(r'\btvpe\b', 'type', line)
    # ison -> json
    line = re.sub(r'\bison\b', 'json', line)
    line = re.sub(r'\bisonb\b', 'jsonb', line)
    # vaues -> values
    line = re.sub(r'\bvaues\b', 'values', line)
    
    return line


def _fix_namespace_dots(line: str) -> str:
    """Corrige puntos en namespaces/usings separados por espacios.
    
    Ej: 'using System .Collections .Generic;' → 'using System.Collections.Generic;'
        'Microsoft .AspNetCore .Mvc' → 'Microsoft.AspNetCore.Mvc'
    """
    # Ya manejado parcialmente por _fix_dot_access, pero reforzamos para cadenas largas
    # Patrón: PascalCase . PascalCase . PascalCase
    line = re.sub(r'([A-Z]\w+)\s*\.\s*([A-Z]\w+)\s*\.\s*([A-Z]\w+)', r'\1.\2.\3', line)
    line = re.sub(r'([A-Z]\w+)\s*\.\s*([A-Z]\w+)', r'\1.\2', line)
    return line


def _fix_code_punctuation(line: str) -> str:
    """Corrige puntuación específica de código.
    
    Ej: 'if (x) {' — no tocar
        Espacio antes de ( en llamadas: 'Method (' → 'Method('
        Espacio antes de ; al final
    """
    # Espacio entre nombre de método y paréntesis (pero no keywords como if, for, while, etc.)
    control_flow = {'if', 'for', 'foreach', 'while', 'switch', 'catch', 'using', 'lock',
                    'return', 'throw', 'in', 'is', 'as', 'new', 'typeof', 'sizeof',
                    'nameof', 'checked', 'unchecked', 'default', 'when', 'select',
                    'from', 'where', 'orderby', 'group', 'join', 'let', 'into'}
    
    def fix_method_paren(m):
        word = m.group(1)
        if word.lower() in control_flow:
            return m.group(0)  # No tocar: 'if (' es correcto
        return f'{word}('
    
    line = re.sub(r'(\b\w+)\s+\(', fix_method_paren, line)
    
    return line


# ═══════════════════════════════════════════════════════════════
# DEDUPLICACIÓN
# ═══════════════════════════════════════════════════════════════

def _remove_duplicate_lines(lines: list[str]) -> list[str]:
    """Elimina líneas duplicadas consecutivas (o casi iguales).
    
    Mantiene la versión más larga si son similares.
    Conserva líneas vacías y llaves solitarias (son significativas en código).
    """
    if not lines:
        return lines

    result = [lines[0]]
    for line in lines[1:]:
        prev = result[-1]
        stripped = line.strip()
        prev_stripped = prev.strip()
        
        # Preservar líneas que son sintácticamente significativas aunque repetidas
        # Ej: '}' puede aparecer varias veces legítimamente
        if stripped in ('{', '}', '', '};', ');', '],', '});', 'break;', 'return;'):
            result.append(line)
            continue

        # Comparar normalizadas
        a = " ".join(prev.lower().split())
        b = " ".join(line.lower().split())

        if a == b:
            continue  # Duplicado exacto

        if len(a) > 10 and len(b) > 10:
            ratio = SequenceMatcher(None, a, b).ratio()
            if ratio > 0.88:
                # Muy similares: quedarse con la más larga
                if len(line.strip()) > len(prev.strip()):
                    result[-1] = line
                continue

        result.append(line)

    return result


# ═══════════════════════════════════════════════════════════════
# PIPELINE PRINCIPAL
# ═══════════════════════════════════════════════════════════════

_LINE_FIXERS = [
    _fix_operators,
    _fix_brackets,
    _fix_string_quotes,
    _fix_razor_syntax,
    _fix_angle_brackets,
    _fix_dot_access,
    _fix_namespace_dots,
    _fix_css_syntax,
    _fix_semicolons,
    _fix_common_ocr_code_chars,
    _fix_underscores,
    _fix_code_punctuation,
]


def clean_lines(lines: list[str]) -> list[str]:
    """Aplica todas las correcciones de post-procesamiento a una lista de líneas.
    
    Pipeline:
    1. Correcciones individuales por línea (operadores, brackets, sintaxis, etc.)
    2. Eliminación de duplicados consecutivos
    """
    cleaned = []
    for line in lines:
        for fixer in _LINE_FIXERS:
            line = fixer(line)
        cleaned.append(line)

    cleaned = _remove_duplicate_lines(cleaned)
    return cleaned
