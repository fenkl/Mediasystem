import os
import re
from collections import defaultdict
import logging
log = logging.getLogger(__name__)

# Pfad zu deinem Projektverzeichnis
project_directory = "."

# Liste der Python-Standardbibliotheken laden (manuell erstellen oder aus einer verlässlichen Quelle beziehen)
standard_libs = {"sys", "os", "json"}

# Regex, um Import-Anweisungen zu erkennen
import_regex = re.compile(r'^\s*(from\s+(\S+)\s+import|import\s+(\S+))')

# Ein Dictionary, um alle gefundenen Module zu speichern
found_modules = defaultdict(int)

# Durch alle Dateien im Projektverzeichnis gehen
for root, dirs, files in os.walk(project_directory):
    for file in files:
        if file.endswith('.py'):
            with open(os.path.join(root, file), 'r') as f:
                for line in f:
                    match = import_regex.match(line)
                    if match:
                        # Entweder den Wert aus der 'from import' oder 'import' Gruppe extrahieren
                        module_name = match.group(2) or match.group(3)
                        # Den Modulnamen vor dem ersten Punkt behalten, um Submodule zu ignorieren
                        module_name = module_name.split('.')[0]
                        found_modules[module_name] += 1

# Filtere Module heraus, die zu Python-Standardbibliotheken gehören oder relative Imports sind
filtered_modules = {module for module in found_modules if module not in standard_libs and not module.startswith('.')}

log.info("Gefundene und gefilterte Module:\n" + "\n".join(f"python3-{module}" for module in sorted(filtered_modules)))
