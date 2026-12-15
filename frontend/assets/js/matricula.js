/* Colégio Mandumbo · matrícula online */
(() => {
  "use strict";

  const $ = (seletor, raiz = document) => raiz.querySelector(seletor);
  const $$ = (seletor, raiz = document) => Array.from(raiz.querySelectorAll(seletor));
  const form = $("#form-matricula");
  if (!form) return;
  const BASE_API = (window.MANDUMBO && window.MANDUMBO.apiBase) || "";

  const TOTAL_PASSOS = 4;
  const LIMITE_FICHEIRO = 5 * 1024 * 1024;
  const MAX_FICHEIROS = 8;
  const EXTENSOES = ["pdf", "jpg", "jpeg", "png", "webp"];
  const CHAVE_RASCUNHO = "mandumbo-matricula-rascunho-v1";
  const OPCOES_FALLBACK = {
    generos: ["Masculino", "Feminino"],
    nacionalidades: ["Angolana", "Outra"],
    turnos: ["Manhã", "Tarde"],
    parentescos: ["Pai", "Mãe", "Tutor legal", "Outro familiar"],
    classes: ["Pré-escolar", ...Array.from({ length: 13 }, (_, i) => `${i + 1}.ª classe`)],
  };
  const NOMES_CAMPOS = {
    aluno_nome: "nome do aluno",
    data_nascimento: "data de nascimento",
    genero: "género",
    nacionalidade: "nacionalidade",
    classe: "classe",
    turno: "turno",
    escola_anterior: "escola anterior",
    encarregado_nome: "nome do encarregado",
    parentesco: "parentesco",
    telefone: "telefone",
    email: "e-mail",
    endereco: "endereço",
    municipio: "município",
    observacoes: "observações",
    consentimento: "consentimento",
  };

  let passoAtual = 1;
  let ficheiros = [];
  let protocoloAtual = "";
  let telefoneAtual = "";

  const entradaFicheiros = $("#documentos");
  const zonaFicheiros = $("[data-zona-ficheiros]");
  const listaFicheiros = $("[data-lista-ficheiros]");
  const erroConsentimento = $("[data-erro-consentimento]");

  /* ---------- Opções ---------- */
  const preencherSelect = (nome, valores) => {
    $$(`[data-opcoes="${nome}"]`).forEach((select) => {
      const atual = select.value;
      while (select.options.length > 1) select.remove(1);
      valores.forEach((valor) => {
        const opcao = document.createElement("option");
        opcao.value = valor;
        opcao.textContent = valor;
        select.append(opcao);
      });
      if (valores.includes(atual)) select.value = atual;
    });
  };

  const carregarOpcoes = async () => {
    try {
      const resposta = await fetch(`${BASE_API}/api/opcoes`);
      if (!resposta.ok) throw new Error();
      const dados = await resposta.json();
      Object.entries(dados).forEach(([nome, valores]) => {
        if (Array.isArray(valores)) preencherSelect(nome, valores);
      });
    } catch {
      Object.entries(OPCOES_FALLBACK).forEach(([nome, valores]) => preencherSelect(nome, valores));
    }
  };

  /* ---------- Alertas ---------- */
  const mostrarAlerta = (mensagem, tipo = "erro") => {
    const alerta = $("[data-alerta]");
    if (!alerta) return;
    alerta.classList.remove("alerta--erro", "alerta--info", "alerta--sucesso");
    alerta.classList.add(`alerta--${tipo}`, "is-visivel");
    alerta.textContent = mensagem;
  };

  const limparAlerta = () => {
    const alerta = $("[data-alerta]");
    if (alerta) {
      alerta.classList.remove("is-visivel");
      alerta.textContent = "";
    }
  };

  const mostrarAlertaConsulta = (mensagem, tipo = "erro") => {
    const alerta = $("[data-alerta-consulta]");
    if (!alerta) return;
    alerta.classList.remove("alerta--erro", "alerta--info", "alerta--sucesso");
    alerta.classList.add(`alerta--${tipo}`, "is-visivel");
    alerta.textContent = mensagem;
  };

  /* ---------- Passos ---------- */
  const mostrarPasso = (numero) => {
    passoAtual = Math.min(Math.max(numero, 1), TOTAL_PASSOS);
    $$("[data-painel]", form).forEach((painel) => {
      painel.classList.toggle("is-ativo", Number(painel.dataset.painel) === passoAtual);
    });
    $$("[data-passo]").forEach((passo) => {
      const n = Number(passo.dataset.passo);
      passo.classList.toggle("is-atual", n === passoAtual);
      passo.classList.toggle("is-concluido", n < passoAtual);
    });
    $$(".passos .passo__linha").forEach((linha, indice) => {
      linha.classList.toggle("is-concluida", indice < passoAtual - 1);
    });
    const voltar = $("[data-voltar]");
    const continuar = $("[data-continuar]");
    const submeter = $("[data-submeter]");
    if (voltar) voltar.hidden = passoAtual === 1;
    if (continuar) continuar.hidden = passoAtual === TOTAL_PASSOS;
    if (submeter) submeter.hidden = passoAtual !== TOTAL_PASSOS;
    limparAlerta();
    if (passoAtual === TOTAL_PASSOS) construirResumo();
  };

  /* ---------- Validação ---------- */
  const validarCampo = (campo) => {
    const valido = campo.checkValidity();
    const caixa = campo.closest(".campo");
    if (caixa) caixa.classList.toggle("tem-erro", !valido);
    if (campo.id === "consentimento" && erroConsentimento) {
      erroConsentimento.classList.toggle("visivel", !campo.checked);
    }
    return valido;
  };

  const validarPasso = () => {
    const painel = $(`[data-painel="${passoAtual}"]`, form);
    if (!painel) return true;
    const campos = $$("input, select, textarea", painel).filter(
      (campo) => campo.type !== "hidden" && !campo.disabled
    );
    let primeiroInvalido = null;
    campos.forEach((campo) => {
      if (!validarCampo(campo) && !primeiroInvalido) primeiroInvalido = campo;
    });
    if (primeiroInvalido) {
      primeiroInvalido.focus();
      mostrarAlerta("Verifique os campos assinalados antes de continuar.");
      return false;
    }
    return true;
  };

  /* ---------- Rascunho ---------- */
  const guardarRascunho = () => {
    const dados = {};
    new FormData(form).forEach((valor, nome) => {
      if (typeof valor === "string" && nome !== "consentimento") dados[nome] = valor;
    });
    try {
      localStorage.setItem(CHAVE_RASCUNHO, JSON.stringify({ passo: passoAtual, dados }));
    } catch {
      /* armazenamento indisponível: seguimos sem rascunho */
    }
  };

  const restaurarRascunho = () => {
    let bruto;
    try {
      bruto = localStorage.getItem(CHAVE_RASCUNHO);
    } catch {
      return false;
    }
    if (!bruto) return false;
    try {
      const { dados = {}, passo } = JSON.parse(bruto);
      Object.entries(dados).forEach(([nome, valor]) => {
        const campo = form.elements.namedItem(nome);
        if (!campo || campo.type === "file" || campo.type === "checkbox") return;
        if (campo.tagName === "SELECT" && ![...campo.options].some((o) => o.value === valor)) return;
        campo.value = valor;
      });
      mostrarPasso(Number.isInteger(passo) ? passo : 1);
      mostrarAlerta("Recuperámos os dados do seu pedido anterior. Continue de onde parou.", "info");
      return true;
    } catch {
      localStorage.removeItem(CHAVE_RASCUNHO);
      return false;
    }
  };

  /* ---------- Ficheiros ---------- */
  const formatarTamanho = (bytes) => {
    if (bytes < 1024) return `${bytes} B`;
    if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(0)} KB`;
    return `${(bytes / (1024 * 1024)).toFixed(1)} MB`;
  };

  const ICONE_FICHEIRO =
    '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8Z"/><path d="M14 2v6h6"/></svg>';

  const renderizarFicheiros = () => {
    if (!listaFicheiros) return;
    listaFicheiros.textContent = "";
    ficheiros.forEach((ficheiro, indice) => {
      const item = document.createElement("div");
      item.className = "ficheiro";

      const icone = document.createElement("span");
      icone.className = "ficheiro__icone";
      icone.innerHTML = ICONE_FICHEIRO;

      const nome = document.createElement("span");
      nome.className = "ficheiro__nome";
      nome.textContent = ficheiro.name;

      const tamanho = document.createElement("span");
      tamanho.className = "ficheiro__tamanho";
      tamanho.textContent = formatarTamanho(ficheiro.size);

      const remover = document.createElement("button");
      remover.className = "ficheiro__remover";
      remover.type = "button";
      remover.setAttribute("aria-label", `Remover ${ficheiro.name}`);
      remover.textContent = "×";
      remover.addEventListener("click", () => {
        ficheiros.splice(indice, 1);
        renderizarFicheiros();
      });

      item.append(icone, nome, tamanho, remover);
      listaFicheiros.append(item);
    });
  };

  const adicionarFicheiros = (novos) => {
    for (const ficheiro of Array.from(novos)) {
      if (ficheiros.length >= MAX_FICHEIROS) {
        mostrarAlerta(`Pode anexar no máximo ${MAX_FICHEIROS} ficheiros.`);
        break;
      }
      const extensao = ficheiro.name.split(".").pop().toLowerCase();
      if (!EXTENSOES.includes(extensao)) {
        mostrarAlerta(`Formato não permitido: «${ficheiro.name}». Use PDF, JPG, PNG ou WEBP.`);
        continue;
      }
      if (ficheiro.size > LIMITE_FICHEIRO) {
        mostrarAlerta(`«${ficheiro.name}» excede o limite de 5 MB.`);
        continue;
      }
      if (ficheiros.some((f) => f.name === ficheiro.name && f.size === ficheiro.size)) continue;
      ficheiros.push(ficheiro);
    }
    renderizarFicheiros();
  };

  if (entradaFicheiros) {
    entradaFicheiros.addEventListener("change", () => {
      adicionarFicheiros(entradaFicheiros.files);
      entradaFicheiros.value = "";
    });
  }

  if (zonaFicheiros) {
    ["dragenter", "dragover"].forEach((evento) =>
      zonaFicheiros.addEventListener(evento, (e) => {
        e.preventDefault();
        zonaFicheiros.classList.add("is-arrastar");
      })
    );
    ["dragleave", "drop"].forEach((evento) =>
      zonaFicheiros.addEventListener(evento, (e) => {
        e.preventDefault();
        zonaFicheiros.classList.remove("is-arrastar");
      })
    );
    zonaFicheiros.addEventListener("drop", (e) => {
      if (e.dataTransfer?.files?.length) adicionarFicheiros(e.dataTransfer.files);
    });
  }

  /* ---------- Resumo ---------- */
  const valorDe = (nome) => {
    const campo = form.elements.namedItem(nome);
    if (!campo) return "—";
    if (nome === "data_nascimento" && campo.value) {
      const [ano, mes, dia] = campo.value.split("-");
      return `${dia}/${mes}/${ano}`;
    }
    return campo.value?.trim() || "—";
  };

  const GRUPOS_RESUMO = [
    {
      titulo: "Aluno",
      campos: [
        ["aluno_nome", "Nome"],
        ["data_nascimento", "Nascimento"],
        ["genero", "Género"],
        ["nacionalidade", "Nacionalidade"],
        ["classe", "Classe"],
        ["turno", "Turno"],
        ["escola_anterior", "Escola anterior"],
      ],
    },
    {
      titulo: "Encarregado de educação",
      campos: [
        ["encarregado_nome", "Nome"],
        ["parentesco", "Relação"],
        ["telefone", "Telefone"],
        ["email", "E-mail"],
        ["municipio", "Município"],
        ["endereco", "Endereço"],
        ["observacoes", "Observações"],
      ],
    },
  ];

  const construirResumo = () => {
    const resumo = $("[data-resumo]");
    if (!resumo) return;
    resumo.textContent = "";
    GRUPOS_RESUMO.forEach((grupo) => {
      const secao = document.createElement("div");
      secao.className = "resumo__secao";
      const titulo = document.createElement("h4");
      titulo.textContent = grupo.titulo;
      const linhas = document.createElement("dl");
      linhas.className = "resumo__linhas";
      grupo.campos.forEach(([nome, rotulo]) => {
        const linha = document.createElement("div");
        linha.className = "resumo__linha";
        const dt = document.createElement("dt");
        dt.textContent = `${rotulo}:`;
        const dd = document.createElement("dd");
        dd.textContent = valorDe(nome);
        linha.append(dt, dd);
        linhas.append(linha);
      });
      secao.append(titulo, linhas);
      resumo.append(secao);
    });
    const secaoDocs = document.createElement("div");
    secaoDocs.className = "resumo__secao";
    const tituloDocs = document.createElement("h4");
    tituloDocs.textContent = "Documentos";
    const docs = document.createElement("p");
    docs.className = "resumo__linha";
    docs.textContent = ficheiros.length
      ? `${ficheiros.length} ficheiro(s): ${ficheiros.map((f) => f.name).join(", ")}`
      : "Nenhum documento anexado (pode entregar na secretaria).";
    secaoDocs.append(tituloDocs, docs);
    resumo.append(secaoDocs);
  };

  /* ---------- Submissão ---------- */
  const mensagemErro = (dados) => {
    const detalhe = dados?.detail;
    if (Array.isArray(detalhe)) {
      const campos = detalhe
        .map((item) => NOMES_CAMPOS[item.loc?.[item.loc.length - 1]] || "")
        .filter(Boolean);
      const unicos = [...new Set(campos)];
      return unicos.length
        ? `Verifique estes campos: ${unicos.join(", ")}.`
        : "Há dados inválidos no formulário. Verifique os campos.";
    }
    if (typeof detalhe === "string") return detalhe;
    return "Não foi possível enviar a matrícula. Tente novamente.";
  };

  form.addEventListener("submit", async (evento) => {
    evento.preventDefault();
    if (!validarPasso()) return;
    const botao = $("[data-submeter]");
    const conteudoOriginal = botao.innerHTML;
    botao.disabled = true;
    botao.innerHTML = '<span class="carregando"></span> A enviar…';
    try {
      const dadosFormulario = new FormData(form);
      ficheiros.forEach((ficheiro) => dadosFormulario.append("documentos", ficheiro, ficheiro.name));
      const resposta = await fetch(`${BASE_API}/api/matriculas`, { method: "POST", body: dadosFormulario });
      const dados = await resposta.json().catch(() => ({}));
      if (!resposta.ok) throw new Error(mensagemErro(dados));
      concluir(dados);
    } catch (erro) {
      mostrarAlerta(erro.message || "Não foi possível enviar a matrícula. Tente novamente.");
      botao.disabled = false;
      botao.innerHTML = conteudoOriginal;
    }
  });

  const concluir = (dados) => {
    try {
      localStorage.removeItem(CHAVE_RASCUNHO);
    } catch {
      /* ignorar */
    }
    protocoloAtual = dados.protocolo || "";
    telefoneAtual = valorDe("telefone");
    const painelFormulario = $("[data-formulario]");
    const sucesso = $("[data-sucesso]");
    if (painelFormulario) painelFormulario.hidden = true;
    if (sucesso) {
      sucesso.classList.add("is-visivel");
      $("[data-protocolo]").textContent = protocoloAtual;
      const comprovativo = $("[data-comprovativo]");
      if (comprovativo) {
        comprovativo.href = `${BASE_API}/api/matriculas/${encodeURIComponent(protocoloAtual)}/comprovativo?telefone=${encodeURIComponent(telefoneAtual)}`;
        comprovativo.hidden = false;
      }
      const ano = $("[data-ano-letivo]");
      if (ano) ano.textContent = dados.ano_letivo ? `Ano letivo ${dados.ano_letivo}` : "";
      sucesso.scrollIntoView({ behavior: "smooth", block: "center" });
    }
  };

  /* ---------- Navegação do assistente ---------- */
  $("[data-continuar]")?.addEventListener("click", () => {
    if (!validarPasso()) return;
    if (passoAtual < TOTAL_PASSOS) {
      mostrarPasso(passoAtual + 1);
      guardarRascunho();
      $(".assistente__topo")?.scrollIntoView({ behavior: "smooth", block: "start" });
    }
  });

  $("[data-voltar]")?.addEventListener("click", () => {
    mostrarPasso(passoAtual - 1);
    guardarRascunho();
    $(".assistente__topo")?.scrollIntoView({ behavior: "smooth", block: "start" });
  });

  form.addEventListener("input", (evento) => {
    const campo = evento.target;
    if (!(campo instanceof HTMLElement)) return;
    const caixa = campo.closest(".campo");
    if (caixa?.classList.contains("tem-erro") && campo.checkValidity()) caixa.classList.remove("tem-erro");
    if (campo.id === "consentimento" && campo.checked) erroConsentimento?.classList.remove("visivel");
    guardarRascunho();
  });

  form.addEventListener("change", (evento) => {
    if (evento.target instanceof HTMLElement) guardarRascunho();
  });

  /* ---------- Separadores ---------- */
  const ativarSeparador = (nome) => {
    $$("[data-separador]").forEach((botao) => {
      botao.setAttribute("aria-selected", String(botao.dataset.separador === nome));
    });
    $$("[data-separador-painel]").forEach((painel) => {
      painel.hidden = painel.dataset.separadorPainel !== nome;
    });
  };

  $$("[data-separador]").forEach((botao) => {
    botao.addEventListener("click", () => ativarSeparador(botao.dataset.separador));
    botao.addEventListener("keydown", (evento) => {
      if (evento.key !== "ArrowRight" && evento.key !== "ArrowLeft") return;
      evento.preventDefault();
      const botoes = $$("[data-separador]");
      const indice = botoes.indexOf(botao);
      const seguinte = botoes[(indice + (evento.key === "ArrowRight" ? 1 : botoes.length - 1)) % botoes.length];
      seguinte.focus();
      ativarSeparador(seguinte.dataset.separador);
    });
  });

  /* ---------- Copiar protocolo ---------- */
  $("[data-copiar]")?.addEventListener("click", async (evento) => {
    const botao = evento.currentTarget;
    try {
      await navigator.clipboard.writeText(protocoloAtual);
      botao.querySelector("span").textContent = "Copiado";
      setTimeout(() => (botao.querySelector("span").textContent = "Copiar"), 2000);
    } catch {
      window.prompt("Copie o protocolo:", protocoloAtual);
    }
  });

  /* ---------- Consulta ---------- */
  const formConsulta = $("#form-consulta");
  const formatarDataHora = (iso) => {
    if (!iso) return "—";
    const data = new Date(iso);
    return Number.isNaN(data.getTime()) ? iso : data.toLocaleString("pt-PT", { dateStyle: "short", timeStyle: "short" });
  };

  const renderizarConsulta = (dados, telefone) => {
    const destino = $("[data-resultado-consulta]");
    if (!destino) return;
    destino.textContent = "";
    const cartao = document.createElement("div");
    cartao.className = "cartao-consulta";

    const topo = document.createElement("div");
    topo.className = "cartao-consulta__topo";
    const protocolo = document.createElement("span");
    protocolo.className = "cartao-consulta__protocolo";
    protocolo.textContent = dados.protocolo;
    const etiqueta = document.createElement("span");
    etiqueta.className = `etiqueta etiqueta--${dados.estado}`;
    etiqueta.textContent = dados.estado_label;
    topo.append(protocolo, etiqueta);

    const titulo = document.createElement("h3");
    titulo.textContent = dados.aluno_nome;

    const lista = document.createElement("dl");
    lista.className = "cartao-consulta__dados";
    [
      ["Classe", dados.classe],
      ["Ano letivo", dados.ano_letivo],
      ["Submetida", formatarDataHora(dados.criado_em)],
      ["Última atualização", formatarDataHora(dados.atualizado_em)],
    ].forEach(([rotulo, valor]) => {
      const bloco = document.createElement("div");
      const dt = document.createElement("dt");
      dt.textContent = rotulo;
      const dd = document.createElement("dd");
      dd.textContent = valor || "—";
      bloco.append(dt, dd);
      lista.append(bloco);
    });

    cartao.append(topo, titulo, lista);

    const acoes = document.createElement("div");
    acoes.className = "sucesso__acoes";
    const comprovativo = document.createElement("a");
    comprovativo.className = "btn btn--ghost";
    comprovativo.href = `${BASE_API}/api/matriculas/${encodeURIComponent(dados.protocolo)}/comprovativo?telefone=${encodeURIComponent(telefone)}`;
    comprovativo.textContent = "Descarregar comprovativo";
    acoes.append(comprovativo);
    cartao.append(acoes);

    destino.append(cartao);
  };

  formConsulta?.addEventListener("submit", async (evento) => {
    evento.preventDefault();
    const protocolo = $("#consulta_protocolo");
    const telefone = $("#consulta_telefone");
    if (!protocolo.checkValidity() || !telefone.checkValidity()) {
      protocolo.reportValidity();
      telefone.reportValidity();
      return;
    }
    const alerta = $("[data-alerta-consulta]");
    if (alerta) alerta.classList.remove("is-visivel");
    const resultado = $("[data-resultado-consulta]");
    if (resultado) resultado.textContent = "";
    const botao = formConsulta.querySelector("button[type=submit]");
    const original = botao.innerHTML;
    botao.disabled = true;
    botao.innerHTML = '<span class="carregando"></span> A consultar…';
    try {
      const params = new URLSearchParams({
        protocolo: protocolo.value.trim(),
        telefone: telefone.value.trim(),
      });
      const resposta = await fetch(`${BASE_API}/api/matriculas/consulta?${params}`);
      const dados = await resposta.json().catch(() => ({}));
      if (!resposta.ok) throw new Error(dados.detail || "Matrícula não encontrada. Confirme os dados.");
      renderizarConsulta(dados, telefone.value.trim());
    } catch (erro) {
      mostrarAlertaConsulta(erro.message || "Não foi possível consultar agora. Tente novamente.");
    } finally {
      botao.disabled = false;
      botao.innerHTML = original;
    }
  });

  /* ---------- Sucesso: ações ---------- */
  $("[data-ir-consulta]")?.addEventListener("click", () => {
    ativarSeparador("consulta");
    const protocolo = $("#consulta_protocolo");
    const telefone = $("#consulta_telefone");
    if (protocolo) protocolo.value = protocoloAtual;
    if (telefone) telefone.value = telefoneAtual;
    protocolo?.focus();
  });

  $("[data-nova-matricula]")?.addEventListener("click", () => {
    form.reset();
    ficheiros = [];
    renderizarFicheiros();
    $$(".campo", form).forEach((campo) => campo.classList.remove("tem-erro"));
    erroConsentimento?.classList.remove("visivel");
    $("[data-sucesso]")?.classList.remove("is-visivel");
    const comprovativo = $("[data-comprovativo]");
    if (comprovativo) comprovativo.hidden = true;
    const painelFormulario = $("[data-formulario]");
    if (painelFormulario) painelFormulario.hidden = false;
    mostrarPasso(1);
    $(".assistente__topo")?.scrollIntoView({ behavior: "smooth", block: "start" });
  });

  /* ---------- Arranque ---------- */
  const hoje = new Date().toISOString().slice(0, 10);
  const dataNascimento = $("#data_nascimento");
  if (dataNascimento) dataNascimento.max = hoje;

  carregarOpcoes().then(() => {
    if (!restaurarRascunho()) mostrarPasso(passoAtual);
  });
})();
