/* Configuração do site: endereço da API quando o frontend é alojado à parte. */
window.MANDUMBO = {
  apiBase: (document.querySelector('meta[name="api-base"]')?.getAttribute("content") || "").replace(/\/+$/, ""),
};
