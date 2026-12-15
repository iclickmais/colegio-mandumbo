/* Colégio Mandumbo · formulário de contacto */
(() => {
  "use strict";

  const form = document.getElementById("form-contacto");
  if (!form) return;
  const alerta = document.querySelector("[data-alerta-contacto]");
  const BASE_API = (window.MANDUMBO && window.MANDUMBO.apiBase) || "";

  const mostrar = (mensagem, tipo) => {
    if (!alerta) return;
    alerta.className = `alerta alerta--${tipo} is-visivel`;
    alerta.textContent = mensagem;
  };

  form.addEventListener("submit", async (evento) => {
    evento.preventDefault();
    if (!form.checkValidity()) {
      form.reportValidity();
      return;
    }
    const botao = form.querySelector("button[type=submit]");
    const original = botao.innerHTML;
    botao.disabled = true;
    botao.innerHTML = '<span class="carregando"></span> A enviar…';
    try {
      const dados = Object.fromEntries(new FormData(form).entries());
      if (!dados.email) delete dados.email;
      if (!dados.telefone) delete dados.telefone;
      const resposta = await fetch(`${BASE_API}/api/contacto`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(dados),
      });
      const corpo = await resposta.json().catch(() => ({}));
      if (!resposta.ok) {
        const detalhe = corpo.detail;
        throw new Error(
          typeof detalhe === "string"
            ? detalhe
            : "Verifique os dados do formulário e tente novamente."
        );
      }
      form.reset();
      mostrar("Mensagem enviada. Obrigado pelo contacto — a secretaria responderá em breve.", "sucesso");
    } catch (erro) {
      mostrar(erro.message || "Não foi possível enviar a mensagem. Tente novamente.", "erro");
    } finally {
      botao.disabled = false;
      botao.innerHTML = original;
    }
  });
})();
