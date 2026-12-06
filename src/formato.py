"""Formato español para los números que se muestran: punto de miles y coma decimal."""


def numero(valor, decimales=0):
    """1282 -> '1.282'; numero(15739137.01, 2) -> '15.739.137,01'."""
    texto = f"{valor:,.{decimales}f}"  # formato inglés: 15,739,137.01
    # Intercambiar , y . (pasando por un carácter temporal para no pisar uno con otro)
    return texto.replace(",", "_").replace(".", ",").replace("_", ".")
