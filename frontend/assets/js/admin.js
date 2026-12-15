/* Colégio Mandumbo · painel da secretaria */
(() => {
  "use strict";

  const $ = (seletor, raiz = document) => raiz.querySelector(seletor);
  const $$ = (seletor, raiz = document) => Array.from(raiz.querySelectorAll(seletor));
  const CHAVE_TOKEN = "mandumbo-admin-token";

  let token = "";
  try {
    token = sessionStorage.getItem(CHAVE_TOKEN) || "";
  } catch {
    token = "";
  }
  let matriculaAberta = null;
  const BASE_API = (window.MANDUMBO && window.MANDUMBO.apiBase) || "";

  const login = $("[data-login]");
  const painel = $("[data-painel-admin]");
  const modal = $("[data-modal]");
  const alertaLogin = $("[data-alerta-login]");
  const formLogin = $("#form-login");
  const formFiltros = $("[data-form-filtros]");

  /* ---------- Apoio ---------- */
  const escapar = (valor) => String(valor ?? "—");

  const formatarData = (iso) => {
    if (!iso) return "—";
    const data = new Date(iso);
    return Number.isNaN(data.getTime()) ? iso : data.toLocaleDateString("pt-PT");
  };

  const formatarDataHora = (iso) => {
    if (!iso) return "—";
    const data = new Date(iso);
    return Number.isNaN(data.getTime())
      ? iso
      : data.toLocaleString("pt-PT", { dateStyle: "short", timeStyle: "short" });
  };

  const formatarTamanho = (bytes = 0) => {
    if (bytes < 1024) return `${bytes} B`;
    if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(0)} KB`;
    return `${(bytes / (1024 * 1024)).toFixed(1)} MB`;
  };

  let temporizadorToast = null;
  const mostrarToast = (mensagem, tipo = "ok") => {
    const toast = $("[data-toast]");
    if (!toast) return;
    toast.className = `toast toast--${tipo} is-visivel`;
    toast.textContent = mensagem;
    clearTimeout(temporizadorToast);
    temporizadorToast = setTimeout(() => toast.classList.remove("is-visivel"), 3800);
  };

  const mostrarAlertaLogin = (mensagem) => {
    if (!alertaLogin) return;
    alertaLogin.className = "alerta alerta--erro is-visivel";
    alertaLogin.textContent = mensagem;
  };

  const limparAlertaLogin = () => {
    if (alertaLogin) {
      alertaLogin.className = "alerta alerta--erro";
      alertaLogin.textContent = "";
    }
  };

  const sair = (avisar = true) => {
    token = "";
    try {
      sessionStorage.removeItem(CHAVE_TOKEN);
    } catch {
      /* ignorar */
    }
    matriculaAberta = null;
    if (modal) modal.hidden = true;
    if (painel) painel.hidden = true;
    if (login) login.hidden = false;
    if (avisar) mostrarToast("Sessão terminada.");
  };

  const api = async (caminho, opcoes = {}) => {
    const cabecalhos = new Headers(opcoes.headers || {});
    if (token) cabecalhos.set("Authorization", `Bearer ${token}`);
    const resposta = await fetch(`${BASE_API}${caminho}`, { ...opcoes, headers: cabecalhos });
    if (resposta.status === 401) {
      sair(false);
      throw new Error("Sessão expirada. Volte a entrar.");
    }
    return resposta;
  };

  const descarregarBlob = (blob, nome) => {
    const url = URL.createObjectURL(blob);
    const link = document.createElement("a");
    link.href = url;
    link.download = nome;
    document.body.append(link);
    link.click();
    link.remove();
    setTimeout(() => URL.revokeObjectURL(url), 1500);
  };

  /* ---------- Opções ---------- */
  const carregarOpcoes = async () => {
    try {
      const resposta = await fetch(`${BASE_API}/api/opcoes`);
      if (!resposta.ok) return;
      const dados = await resposta.json();
      const seletorFiltro = $("[data-filtro-estado]");
      const seletorModal = $("[data-modal-estado]");
      (dados.estados || []).forEach(({ valor, rotulo }) => {
        [seletorFiltro, seletorModal].forEach((select) => {
          if (!select) return;
          const opcao = document.createElement("option");
          opcao.value = valor;
          opcao.textContent = rotulo;
          select.append(opcao);
        });
      });
    } catch {
      /* manter opções existentes */
    }
  };

  /* ---------- Estatísticas ---------- */
  const carregarEstatisticas = async () => {
    const resposta = await api("/api/admin/estatisticas");
    if (!resposta.ok) return;
    const dados = await resposta.json();
    const escrever = (chave, valor) => {
      const alvo = $(`[data-stat="${chave}"]`);
      if (alvo) alvo.textContent = String(valor);
    };
    escrever("total", dados.total);
    escrever("hoje", dados.hoje);
    escrever("em_analise", dados.por_estado?.em_analise || 0);
    escrever("mensagens", dados.mensagens_nao_lidas);
  };

  /* ---------- Matrículas ---------- */
  const criarEtiqueta = (estado, rotulo) => {
    const etiqueta = document.createElement("span");
    etiqueta.className = `etiqueta etiqueta--${estado}`;
    etiqueta.textContent = rotulo || estado;
    return etiqueta;
  };

  const celulaAluno = (item) => {
    const td = document.createElement("td");
    const caixa = document.createElement("div");
    caixa.className = "tabela__aluno";
    const nome = document.createElement("strong");
    nome.textContent = item.aluno_nome;
    const detalhe = document.createElement("span");
    detalhe.textContent = `${item.classe} · ${item.protocolo}`;
    caixa.append(nome, detalhe);
    td.append(caixa);
    return td;
  };

  const celulaEncarregado = (item) => {
    const td = document.createElement("td");
    const caixa = document.createElement("div");
    caixa.className = "tabela__aluno";
    const nome = document.createElement("strong");
    nome.textContent = item.encarregado_nome;
    const telefone = document.createElement("span");
    telefone.textContent = item.telefone;
    caixa.append(nome, telefone);
    td.append(caixa);
    return td;
  };

  const renderizarMatriculas = (itens) => {
    const tabela = $("[data-tabela]");
    const vazio = $("[data-vazio]");
    if (!tabela) return;
    tabela.textContent = "";
    if (vazio) vazio.hidden = itens.length > 0;
    itens.forEach((item) => {
      const linha = document.createElement("tr");

      const protocolo = document.createElement("td");
      protocolo.textContent = item.protocolo;

      const estado = document.createElement("td");
      estado.append(criarEtiqueta(item.estado, item.estado_label));

      const data = document.createElement("td");
      data.textContent = formatarData(item.criado_em);

      const acoes = document.createElement("td");
      const botao = document.createElement("button");
      botao.type = "button";
      botao.className = "botao-icone";
      botao.setAttribute("aria-label", `Ver pedido de ${item.aluno_nome}`);
      botao.innerHTML =
        '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M2 12s3.5-7 10-7 10 7 10 7-3.5 7-10 7-10-7-10-7Z"/><circle cx="12" cy="12" r="3"/></svg>';
      botao.addEventListener("click", () => abrirDetalhe(item.id));
      acoes.append(botao);

      linha.append(protocolo, celulaAluno(item), celulaEncarregado(item), estado, data, acoes);
      tabela.append(linha);
    });
  };

  const carregarMatriculas = async () => {
    const params = new URLSearchParams();
    if (formFiltros) {
      new FormData(formFiltros).forEach((valor, chave) => {
        if (typeof valor === "string" && valor.trim()) params.set(chave, valor.trim());
      });
    }
    try {
      const resposta = await api(`/api/admin/matriculas?${params.toString()}`);
      if (!resposta.ok) throw new Error("Não foi possível carregar as matrículas.");
      const dados = await resposta.json();
      renderizarMatriculas(dados.itens || []);
    } catch (erro) {
      mostrarToast(erro.message, "erro");
    }
  };

  /* ---------- Detalhe ---------- */
  const ICONE_DOCUMENTO =
    '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8Z"/><path d="M14 2v6h6"/></svg>';

  const descarregarDocumento = async (id, indice, nome) => {
    try {
      const resposta = await api(`/api/admin/matriculas/${id}/documentos/${indice}`);
      if (!resposta.ok) throw new Error("Documento indisponível.");
      descarregarBlob(await resposta.blob(), nome);
    } catch (erro) {
      mostrarToast(erro.message, "erro");
    }
  };

  const abrirDetalhe = async (id) => {
    try {
      const resposta = await api(`/api/admin/matriculas/${id}`);
      if (!resposta.ok) throw new Error("Não foi possível abrir o pedido.");
      const item = await resposta.json();
      matriculaAberta = item;

      $("[data-modal-titulo]").textContent = item.aluno_nome;
      $("[data-modal-protocolo]").textContent = `${item.protocolo} · submetida em ${formatarDataHora(item.criado_em)}`;

      const corpo = $("[data-modal-corpo]");
      corpo.textContent = "";
      const lista = document.createElement("dl");
      lista.className = "detalhe-grade";
      const campos = [
        ["Estado", item.estado_label],
        ["Classe", item.classe],
        ["Turno", item.turno],
        ["Ano letivo", item.ano_letivo],
        ["Nascimento", formatarData(item.data_nascimento)],
        ["Género", item.genero],
        ["Nacionalidade", item.nacionalidade],
        ["Escola anterior", item.escola_anterior],
        ["Encarregado", item.encarregado_nome],
        ["Relação", item.parentesco],
        ["Telefone", item.telefone],
        ["E-mail", item.email],
        ["Endereço", item.endereco],
        ["Município", item.municipio],
        ["Observações", item.observacoes],
        ["Última atualização", formatarDataHora(item.atualizado_em)],
      ];
      campos.forEach(([rotulo, valor]) => {
        if (!valor) return;
        const bloco = document.createElement("div");
        const dt = document.createElement("dt");
        dt.textContent = rotulo;
        const dd = document.createElement("dd");
        dd.textContent = escapar(valor);
        bloco.append(dt, dd);
        lista.append(bloco);
      });
      corpo.append(lista);

      const docs = $("[data-modal-documentos]");
      docs.textContent = "";
      if (!item.documentos?.length) {
        const vazio = document.createElement("p");
        vazio.className = "campo__ajuda";
        vazio.textContent = "Nenhum documento anexado a este pedido.";
        docs.append(vazio);
      } else {
        item.documentos.forEach((documento) => {
          const botao = document.createElement("button");
          botao.type = "button";
          botao.className = "documento";
          botao.innerHTML = ICONE_DOCUMENTO;
          const nome = document.createElement("span");
          nome.textContent = documento.nome_original;
          const tamanho = document.createElement("small");
          tamanho.textContent = formatarTamanho(documento.tamanho);
          botao.append(nome, tamanho);
          botao.addEventListener("click", () =>
            descarregarDocumento(item.id, documento.indice, documento.nome_original)
          );
          docs.append(botao);
        });
      }

      const seletorEstado = $("[data-modal-estado]");
      if (seletorEstado) seletorEstado.value = item.estado;

      modal.hidden = false;
      document.body.style.overflow = "hidden";
      $("[data-fechar-modal]")?.focus();
    } catch (erro) {
      mostrarToast(erro.message, "erro");
    }
  };

  const fecharModal = () => {
    if (!modal) return;
    modal.hidden = true;
    document.body.style.overflow = "";
    matriculaAberta = null;
  };

  $("[data-guardar-estado]")?.addEventListener("click", async () => {
    if (!matriculaAberta) return;
    const seletor = $("[data-modal-estado]");
    const estado = seletor?.value;
    if (!estado) return;
    try {
      const resposta = await api(`/api/admin/matriculas/${matriculaAberta.id}`, {
        method: "PATCH",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ estado }),
      });
      if (!resposta.ok) throw new Error("Não foi possível atualizar o estado.");
      mostrarToast("Estado atualizado com sucesso.");
      fecharModal();
      // O Vercel Blob pode demorar alguns segundos a propagar a atualização.
      setTimeout(() => {
        carregarMatriculas();
        carregarEstatisticas();
      }, 2500);
    } catch (erro) {
      mostrarToast(erro.message, "erro");
    }
  });

  /* ---------- Mensagens ---------- */
  const carregarMensagens = async () => {
    try {
      const resposta = await api("/api/admin/contactos");
      if (!resposta.ok) throw new Error("Não foi possível carregar as mensagens.");
      const dados = await resposta.json();
      renderizarMensagens(dados.itens || []);
    } catch (erro) {
      mostrarToast(erro.message, "erro");
    }
  };

  const marcarMensagem = async (mensagem, lido) => {
    try {
      const resposta = await api(`/api/admin/contactos/${mensagem.id}`, {
        method: "PATCH",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ lido }),
      });
      if (!resposta.ok) throw new Error("Não foi possível atualizar a mensagem.");
      setTimeout(() => {
        carregarMensagens();
        carregarEstatisticas();
      }, 1500);
    } catch (erro) {
      mostrarToast(erro.message, "erro");
    }
  };

  const renderizarMensagens = (itens) => {
    const caixa = $("[data-mensagens]");
    const vazio = $("[data-vazio-mensagens]");
    if (!caixa) return;
    caixa.textContent = "";
    if (vazio) vazio.hidden = itens.length > 0;
    itens.forEach((mensagem) => {
      const artigo = document.createElement("article");
      artigo.className = `mensagem${mensagem.lido ? "" : " mensagem--nova"}`;

      const topo = document.createElement("div");
      topo.className = "mensagem__topo";
      const nome = document.createElement("strong");
      nome.textContent = mensagem.nome;
      const meta = document.createElement("span");
      meta.className = "mensagem__meta";
      const contactos = [mensagem.email, mensagem.telefone].filter(Boolean).join(" · ");
      meta.textContent = `${contactos ? contactos + " · " : ""}${formatarDataHora(mensagem.criado_em)}`;
      topo.append(nome, meta);

      const assunto = document.createElement("p");
      assunto.className = "mensagem__assunto";
      assunto.textContent = mensagem.assunto;

      const texto = document.createElement("p");
      texto.className = "mensagem__texto";
      texto.textContent = mensagem.mensagem;

      const acoes = document.createElement("div");
      acoes.className = "mensagem__acoes";
      const marcar = document.createElement("button");
      marcar.type = "button";
      marcar.className = "btn btn--ghost";
      marcar.textContent = mensagem.lido ? "Marcar como nova" : "Marcar como lida";
      marcar.addEventListener("click", () => marcarMensagem(mensagem, !mensagem.lido));
      acoes.append(marcar);

      if (mensagem.email) {
        const responder = document.createElement("a");
        responder.className = "btn btn--dark";
        responder.href = `mailto:${mensagem.email}?subject=${encodeURIComponent("Re: " + mensagem.assunto)}`;
        responder.textContent = "Responder por e-mail";
        acoes.append(responder);
      }
      if (mensagem.telefone) {
        const telefone = document.createElement("a");
        telefone.className = "btn btn--ghost";
        telefone.href = `https://wa.me/${mensagem.telefone.replace(/\D/g, "")}`;
        telefone.target = "_blank";
        telefone.rel = "noopener";
        telefone.textContent = "WhatsApp";
        acoes.append(telefone);
      }

      artigo.append(topo, assunto, texto, acoes);
      caixa.append(artigo);
    });
  };

  /* ---------- Exportação ---------- */
  $("[data-exportar]")?.addEventListener("click", async () => {
    try {
      const resposta = await api("/api/admin/exportar.csv");
      if (!resposta.ok) throw new Error("Não foi possível exportar.");
      descarregarBlob(await resposta.blob(), "matriculas-mandumbo.csv");
      mostrarToast("Exportação pronta.");
    } catch (erro) {
      mostrarToast(erro.message, "erro");
    }
  });

  $("[data-backup]")?.addEventListener("click", async () => {
    try {
      const resposta = await api("/api/admin/backup.zip");
      if (!resposta.ok) throw new Error("Não foi possível criar o backup.");
      descarregarBlob(await resposta.blob(), `backup-mandumbo-${new Date().toISOString().slice(0, 10)}.zip`);
      mostrarToast("Backup descarregado.");
    } catch (erro) {
      mostrarToast(erro.message, "erro");
    }
  });

  /* ---------- Abas ---------- */
  $$("[data-aba]").forEach((botao) => {
    botao.addEventListener("click", () => {
      $$("[data-aba]").forEach((b) => b.setAttribute("aria-selected", String(b === botao)));
      $$("[data-conteudo-aba]").forEach((secao) => {
        secao.hidden = secao.dataset.conteudoAba !== botao.dataset.aba;
      });
    });
  });

  /* ---------- Login / arranque ---------- */
  formLogin?.addEventListener("submit", async (evento) => {
    evento.preventDefault();
    const campoUtilizador = $("#user");
    const campo = $("#password");
    if (!campoUtilizador?.checkValidity()) {
      campoUtilizador?.reportValidity();
      return;
    }
    if (!campo?.checkValidity()) {
      campo?.reportValidity();
      return;
    }
    const botao = formLogin.querySelector("button[type=submit]");
    const original = botao.innerHTML;
    botao.disabled = true;
    botao.innerHTML = '<span class="carregando"></span> A entrar…';
    limparAlertaLogin();
    try {
      const resposta = await fetch(`${BASE_API}/api/admin/login`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ user: campoUtilizador.value.trim(), password: campo.value }),
      });
      const dados = await resposta.json().catch(() => ({}));
      if (!resposta.ok) throw new Error(dados.detail || "Não foi possível entrar.");
      token = dados.token;
      sessionStorage.setItem(CHAVE_TOKEN, token);
      campo.value = "";
      campoUtilizador.value = "";
      await iniciar();
    } catch (erro) {
      mostrarAlertaLogin(erro.message);
    } finally {
      botao.disabled = false;
      botao.innerHTML = original;
    }
  });

  $("[data-sair]")?.addEventListener("click", () => sair());

  const mostrarPainel = () => {
    if (login) login.hidden = true;
    if (painel) painel.hidden = false;
  };

  const iniciar = async () => {
    if (!token) return;
    try {
      await carregarOpcoes();
      await carregarEstatisticas();
      await Promise.all([carregarMatriculas(), carregarMensagens()]);
      mostrarPainel();
    } catch (erro) {
      if (token) {
        mostrarToast(erro.message, "erro");
        mostrarPainel();
      }
    }
  };

  /* ---------- Fechar modal ---------- */
  $("[data-fechar-modal]")?.addEventListener("click", fecharModal);
  $("[data-fechar-modal2]")?.addEventListener("click", fecharModal);
  modal?.addEventListener("click", (evento) => {
    if (evento.target === modal) fecharModal();
  });
  document.addEventListener("keydown", (evento) => {
    if (evento.key === "Escape" && modal && !modal.hidden) fecharModal();
  });

  formFiltros?.addEventListener("submit", (evento) => {
    evento.preventDefault();
    carregarMatriculas();
  });

  iniciar();
})();
