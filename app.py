"""Dashboard que consulta um WMS (Web Map Service), lista as camadas e mostra as escolhidas num mapa.

Uso:  python app.py          usa a porta 8065 ou, se estiver ocupada, a primeira livre a seguir
      python app.py 8070     usa a porta indicada
O endereço a abrir no navegador aparece na janela ao arrancar.
"""
import socket
import sys
import unicodedata
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

import dash_leaflet as dl
import requests
from dash import Dash, Input, Output, State, dcc, html, no_update
from owslib.wms import WebMapService

URL_INICIAL = "https://geoservicoscenso2022.ibge.gov.br/geoserver/censo2022/ows?version=1.3.0"
CENTRO_BRASIL, ZOOM_INICIAL = [-14.5, -54.5], 4
PORTA = 8065  # a 8050 é de outra aplicação
ZOOM_MAXIMO = 19  # limite do mapa de fundo; sem isto as camadas WMS desapareciam acima de 18
CRS_MAPA = "EPSG:3857"  # sistema de coordenadas do mapa; as imagens são pedidas ao WMS neste sistema
CRS_EQUIVALENTES = {"EPSG:3857", "EPSG:900913"}
PARAMETROS_WMS = {"service", "request", "version"}


def inteiro(n):
    """Número inteiro com ponto nos milhares: 28.462"""
    return f"{n:,}".replace(",", ".")


def normalizar(texto):
    """Minúsculas e sem acentos, para o filtro encontrar «município» ao escrever «municipio»."""
    decomposto = unicodedata.normalize("NFD", texto.casefold())
    return "".join(c for c in decomposto if not unicodedata.combining(c))


def separar_url(url):
    """Devolve (endereço base sem service/request/version, versão WMS indicada ou 1.3.0)."""
    partes = urlsplit(url.strip())
    if partes.scheme not in ("http", "https") or not partes.netloc:
        raise ValueError("O endereço tem de começar por http:// ou https://")
    parametros = parse_qsl(partes.query, keep_blank_values=True)
    versao = next((v for k, v in parametros if k.lower() == "version"), "1.3.0")
    if versao not in ("1.1.1", "1.3.0"):
        versao = "1.3.0"
    resto = [(k, v) for k, v in parametros if k.lower() not in PARAMETROS_WMS]
    base = urlunsplit((partes.scheme, partes.netloc, partes.path, urlencode(resto), ""))
    return base, versao


def com_parametros(base, **parametros):
    return base + ("&" if "?" in base else "?") + urlencode(parametros)


def limites(camada):
    """Limites [[sul, oeste], [norte, este]] em graus, ou None se o serviço não os der."""
    caixa = camada.boundingBoxWGS84
    if not caixa:
        return None
    oeste, sul, este, norte = caixa
    sul, norte = max(sul, -85.0), min(norte, 85.0)
    if oeste >= este or sul >= norte:
        return None
    return [[sul, oeste], [norte, este]]


def consultar_wms(url):
    """Lê o GetCapabilities e devolve o serviço com a lista de camadas."""
    base, versao = separar_url(url)
    resposta = requests.get(
        com_parametros(base, service="WMS", version=versao, request="GetCapabilities"),
        timeout=(15, 120),
    )
    resposta.raise_for_status()
    wms = WebMapService(base, version=versao, xml=resposta.content)
    camadas = [
        {
            "nome": nome,
            "titulo": (camada.title or nome).strip(),
            "limites": limites(camada),
            "no_mapa": bool(CRS_EQUIVALENTES & {str(c).upper() for c in camada.crsOptions or []}),
        }
        for nome, camada in wms.contents.items()
    ]
    camadas.sort(key=lambda c: c["titulo"].casefold())
    return {
        "base": base,
        "versao": versao,
        "titulo": wms.identification.title or base,
        "camadas": camadas,
    }


app = Dash(__name__, title="Camadas WMS")

app.layout = html.Div(className="pagina", children=[
    dcc.Store(id="servico"),
    dcc.Store(id="anteriores", data=[]),
    html.Div(className="painel", children=[
        html.H1("Camadas WMS"),
        html.Label("Endereço do WMS (serviço de mapas na Web)", htmlFor="url"),
        dcc.Input(id="url", type="url", value=URL_INICIAL, className="campo"),
        html.Button("Consultar", id="consultar", className="botao"),
        dcc.Loading(html.Div(id="estado", className="estado", role="status"), type="dot"),
        html.Label("Filtrar camadas", htmlFor="filtro"),
        dcc.Input(id="filtro", type="text", placeholder="Título ou nome", className="campo"),
        html.Div(id="contagem", className="estado"),
        dcc.Checklist(id="escolha", options=[], value=[], className="lista"),
    ]),
    html.Div(className="zona-mapa", children=[
        dl.Map(id="mapa", center=CENTRO_BRASIL, zoom=ZOOM_INICIAL, className="mapa", children=[
            dl.TileLayer(
                url="https://tile.openstreetmap.org/{z}/{x}/{y}.png", maxZoom=ZOOM_MAXIMO,
                attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>',
            ),
            dl.LayerGroup(id="camadas"),
            dl.ScaleControl(position="bottomleft", imperial=False),
        ]),
        html.Div(id="aviso", className="aviso", role="alert"),
        html.Div(id="legenda", className="legenda", hidden=True),
    ]),
])


@app.callback(
    Output("servico", "data"),
    Output("estado", "children"),
    Output("escolha", "value"),
    Output("filtro", "value"),
    Input("consultar", "n_clicks"),
    Input("url", "n_submit"),
    State("url", "value"),
)
def ao_consultar(_cliques, _enter, url):
    try:
        servico = consultar_wms(url or "")
    except requests.HTTPError as erro:
        mensagem = f"O serviço respondeu com o erro {erro.response.status_code}."
    except requests.Timeout:
        mensagem = "O serviço não respondeu a tempo."
    except requests.RequestException as erro:
        mensagem = f"Não foi possível ligar ao serviço: {erro}"
    except ValueError as erro:
        mensagem = str(erro)
    except Exception as erro:  # resposta que não é um GetCapabilities válido
        mensagem = f"A resposta não é um WMS válido: {erro}"
    else:
        return servico, servico["titulo"], [], ""
    return None, html.Span(mensagem, className="erro"), [], ""


@app.callback(
    Output("escolha", "options"),
    Output("contagem", "children"),
    Input("servico", "data"),
    Input("filtro", "value"),
    State("escolha", "value"),
)
def listar(servico, filtro, escolhidas):
    if not servico:
        return [], ""
    termos = normalizar(filtro or "").split()
    camadas = servico["camadas"]
    encontradas = {
        c["nome"] for c in camadas
        if all(t in normalizar(f"{c['titulo']} {c['nome']}") for t in termos)
    }
    # As já escolhidas ficam sempre no topo da lista, para se poderem desligar.
    marcadas = set(escolhidas or [])
    visiveis = [c for c in camadas if c["nome"] in marcadas]
    visiveis += [c for c in camadas if c["nome"] in encontradas - marcadas]
    opcoes = [
        {
            "value": c["nome"],
            "disabled": not c["no_mapa"],
            # Texto simples: com componentes aqui, o Dash deixava linhas em branco ao trocar de lista.
            "label": f"{c['titulo']}\n{c['nome']}"
                     + ("" if c["no_mapa"] else f" (não disponível em {CRS_MAPA})"),
        }
        for c in visiveis
    ]
    return opcoes, f"{inteiro(len(encontradas))} de {inteiro(len(camadas))} camadas"


@app.callback(
    Output("camadas", "children"),
    Output("legenda", "children"),
    Output("legenda", "hidden"),
    Output("mapa", "viewport"),
    Output("anteriores", "data"),
    Output("aviso", "children"),
    Input("escolha", "value"),
    State("servico", "data"),
    State("anteriores", "data"),
)
def desenhar(escolhidas, servico, anteriores):
    if not servico or not escolhidas:
        return [], [], True, no_update, [], ""
    por_nome = {c["nome"]: c for c in servico["camadas"]}
    escolhidas = [n for n in escolhidas if n in por_nome]
    base, versao = servico["base"], servico["versao"]
    no_mapa = [
        dl.WMSTileLayer(
            id={"tipo": "wms", "base": base, "camada": nome},
            url=base, layers=nome, version=versao,
            format="image/png", transparent=True, zIndex=10 + ordem, maxZoom=ZOOM_MAXIMO,
            eventHandlers={"tileerror": {"variable": "camadasWms.avisos.falhou"}},
        )
        for ordem, nome in enumerate(escolhidas)
    ]
    # A última camada escolhida fica por cima e aparece primeiro na legenda.
    legenda = [
        html.Figure([
            html.Figcaption(por_nome[nome]["titulo"]),
            html.Img(
                src=com_parametros(base, service="WMS", version="1.1.1", request="GetLegendGraphic",
                                   format="image/png", layer=nome),
                alt="Legenda não disponível",
            ),
        ], key=nome)
        for nome in reversed(escolhidas)
    ]
    novas = [n for n in escolhidas if n not in (anteriores or [])]
    vista = no_update
    if novas and por_nome[novas[-1]]["limites"]:
        vista = {"bounds": por_nome[novas[-1]]["limites"], "transition": "fitBounds"}
    return no_mapa, legenda, False, vista, escolhidas, ""


def porta_livre(porta):
    """Verdadeiro se nenhum programa estiver a usar a porta neste computador."""
    with socket.socket() as s:
        s.settimeout(0.5)
        if s.connect_ex(("127.0.0.1", porta)) == 0:
            return False
    with socket.socket() as s:
        if sys.platform != "win32":  # aceita portas acabadas de fechar, como faz o servidor
            s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        try:
            s.bind(("127.0.0.1", porta))
        except OSError:
            return False
    return True


if __name__ == "__main__":
    if len(sys.argv) > 1:
        if not sys.argv[1].isdigit() or not 1 <= int(sys.argv[1]) <= 65535:
            sys.exit("A porta tem de ser um número entre 1 e 65535.")
        porta = int(sys.argv[1])
        if not porta_livre(porta):
            sys.exit(f"A porta {porta} está ocupada por outro programa. Escolha outra.")
    else:
        porta = next((p for p in range(PORTA, PORTA + 50) if porta_livre(p)), None)
        if porta is None:
            sys.exit(f"Não há portas livres entre {PORTA} e {PORTA + 49}.")
        if porta != PORTA:
            print(f"A porta {PORTA} está ocupada por outro programa; uso a {porta}.")
    print(f"Abra no navegador: http://127.0.0.1:{porta}", flush=True)
    app.run(host="127.0.0.1", port=porta, debug=False)
