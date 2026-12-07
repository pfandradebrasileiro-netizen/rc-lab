from pyscript import document

import circuit
import ui

ui.init()
circuit.init()
carregando = document.getElementById("carregando")
if carregando:
    carregando.remove()
