# Dashboard de camadas WMS

![Dashboard com a lista de camadas à esquerda e o mapa da densidade demográfica por município em 2022, com a legenda](imagens/dashboard.png)

Aplicação web em Python, feita com a biblioteca Dash. Consulta um WMS (Web Map Service, serviço de mapas na Web), lista as camadas e mostra num mapa as que forem escolhidas. Funciona sozinha: não usa inteligência artificial, nem o QGIS, nem o plugin MCP.

**O WMS usado é do IBGE (Instituto Brasileiro de Geografia e Estatística)**: o serviço de mapas do Censo 2022. As camadas e as legendas são do IBGE; esta aplicação apenas as consulta e mostra, e não é um produto do IBGE.

## Conteúdo da pasta

| Ficheiro | O que é |
|---|---|
| `app.py` | A aplicação |
| `assets/estilo.css` | O aspeto da página |
| `assets/avisos.js` | O aviso que aparece quando o serviço não devolve uma imagem |
| `imagens/dashboard.png` | A imagem mostrada no início desta página |
| `requirements.txt` | As bibliotecas necessárias, com as versões testadas |

## Como usar

Precisa de Python 3 (testado na versão 3.13) e de acesso à Internet. Na pasta do projeto:

```
python -m pip install -r requirements.txt
python app.py
```

Depois abra no navegador o endereço que aparece na janela, normalmente http://127.0.0.1:8065. Se a porta 8065 estiver ocupada, a aplicação usa a primeira livre a seguir. Para escolher a porta: `python app.py 8070`. Para parar, prima Ctrl+C na janela onde a aplicação está a correr.

1. A aplicação consulta logo o WMS do Censo 2022 do IBGE. Para usar outro, mude o endereço e carregue em **Consultar**.
2. Filtre a lista por palavras do título ou do nome, com ou sem acentos. As camadas marcadas passam para o topo da lista.
3. Marque uma ou mais camadas. A última marcada fica por cima e o mapa enquadra-a.

## Limitações

- O WMS devolve imagens. O mapa não dá acesso aos valores nem à tabela de atributos.
- Só se podem escolher camadas que o serviço disponibilize em EPSG:3857, o sistema de coordenadas do mapa.
- Não há suporte para serviços que peçam utilizador e palavra-passe.
- A lista não mostra os grupos em que o serviço organize as camadas.

## Fontes

- Camadas: IBGE, https://geoservicoscenso2022.ibge.gov.br/geoserver/censo2022/ows?version=1.3.0
- Mapa de fundo: OpenStreetMap

## Alterações

- 27/12/2026: primeira versão.
- 27/12/2026: corrigidos erros internos do mapa, camadas que se perdiam ao marcar várias seguidas e camadas que desapareciam no zoom máximo; filtro sem acentos; camadas marcadas no topo; aviso quando o serviço não devolve o mapa.
- 27/12/2026: escolha automática de uma porta livre.
- 27/12/2026: porta habitual passou de 8050 para 8065, porque a 8050 é usada por outra aplicação.
- 28/12/2026: corrigidas as linhas em branco que podiam aparecer na lista ao mudar o filtro ou o WMS; indicação de que o WMS é do IBGE.

## Licença

O código está sob a licença [MIT](LICENSE), de Ronaldo. As camadas e as legendas são do IBGE e o mapa de fundo é do OpenStreetMap: seguem as condições das respetivas fontes.
