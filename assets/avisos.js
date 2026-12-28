// Mostra um aviso quando o WMS não devolve a imagem de uma camada.
window.camadasWms = {
  avisos: {
    falhou: function (evento) {
      dash_clientside.set_props("aviso", {
        children: "O serviço não devolveu parte do mapa da camada " + evento.target.wmsParams.layers + ".",
      });
    },
  },
};
