# Laboratório do circuito RC

Mesmo HTML e CSS da versão original; toda a lógica em Python, executada no navegador via PyScript (Pyodide).
Removidas as seções **Fórmulas** e **Resultados**. Chart.js e KaTeX não são mais usados: os gráficos são SVG gerados em Python.

## Árvore

```
index.html
pyscript.toml    lista dos arquivos Python carregados no navegador
css/style.css
py/main.py       ponto de entrada
py/util.py       conversão e formatação numérica
py/rc.py         modelo e fórmulas (sem DOM)
py/calculus.py   taxas, TVM, retas, potência máxima, energia
py/analysis.py   CSV, derivada central, regressão de ln(V0 − v), erro, R²
py/plots.py      gráficos em SVG
py/ui.py         controles, gráficos e animação das curvas
py/circuit.py    circuito animado (chave A/B, resistor, capacitor, medidores, osciloscópio)
tests/test_rc.py
```

## Executar

O PyScript busca os `.py` por HTTP, então `file://` não funciona. Na pasta do projeto:

```
python -m http.server 8000
```

e abrir http://localhost:8000. Precisa de internet (PyScript 2024.11.1 vem de pyscript.net). A primeira carga leva alguns segundos.

## Testes (C1–C26, sem navegador)

```
python -m unittest discover -s tests -v
```

## API (Python)

- `rc.simulate(V0, R, C, mode="charge", t_max=None, n=500)` → dict com `t, v, i, vR, dv, p, tau, t50, t90, fc, energia`
- `calculus.calculus(V0, R, C, t1=0, t2=None, t0=0, eps=None)`
- `analysis.analyze(texto_csv, V0, tau_teorico)`
- `rc.step(v, Vs, R, C, dt)` → `(v_novo, i)`
- Entradas inválidas lançam `ValueError` com mensagem em português.

## Observação

O campo ε (V) continua no formulário e é validado, mas não aparece em nenhum resultado, pois o tempo ε–t estava na seção Resultados removida.
