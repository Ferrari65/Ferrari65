# Banner animado do perfil

Gera o banner (`img/hero.svg`) e as faixas com drone (`img/voo-1.svg`, `img/voo-2.svg`).
Tudo é desenhado em Python: o ortomosaico sintético de canavial, o NDVI e as falhas de plantio.

1. Coloque `Montserrat.ttf` (Google Fonts) e as versões `mont400.ttf` e `mont600.ttf` em `fonts/`.
2. Crie a pasta `build/` e rode, da raiz do repositório:

```
python3 scripts/banner/render2.py
python3 scripts/banner/build_svg.py
python3 scripts/banner/strip.py
```

Requer `numpy`, `opencv-python` e `pillow`.
