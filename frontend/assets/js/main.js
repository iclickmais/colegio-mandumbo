/* Colégio Mandumbo · interações base */
(() => {
  "use strict";

  const $ = (seletor, raiz = document) => raiz.querySelector(seletor);
  const $$ = (seletor, raiz = document) => Array.from(raiz.querySelectorAll(seletor));
  const reduzirMovimento = window.matchMedia("(prefers-reduced-motion: reduce)").matches;

  /* Cabeçalho */
  const header = $("[data-header]");
  const atualizarHeader = () => {
    if (header) header.classList.toggle("is-scrolled", window.scrollY > 8);
  };
  atualizarHeader();
  window.addEventListener("scroll", atualizarHeader, { passive: true });

  /* Menu */
  const toggle = $("[data-nav-toggle]");
  const nav = $("[data-nav]");
  if (toggle && nav) {
    toggle.addEventListener("click", () => {
      const aberto = nav.classList.toggle("is-open");
      toggle.setAttribute("aria-expanded", String(aberto));
      toggle.setAttribute("aria-label", aberto ? "Fechar menu" : "Abrir menu");
    });
    nav.querySelectorAll("a").forEach((link) =>
      link.addEventListener("click", () => {
        nav.classList.remove("is-open");
        toggle.setAttribute("aria-expanded", "false");
      })
    );
  }

  /* Página atual */
  const pagina = document.body.dataset.pagina;
  $$("[data-nav] a[data-pagina]").forEach((link) => {
    if (link.dataset.pagina === pagina) link.setAttribute("aria-current", "page");
  });

  /* Entradas em scroll */
  const revelar = $$(".reveal");
  if ("IntersectionObserver" in window && !reduzirMovimento) {
    const observador = new IntersectionObserver(
      (entradas) => {
        entradas.forEach((entrada) => {
          if (entrada.isIntersecting) {
            entrada.target.classList.add("is-visible");
            observador.unobserve(entrada.target);
          }
        });
      },
      { threshold: 0.12, rootMargin: "0px 0px -40px" }
    );
    revelar.forEach((el) => observador.observe(el));
  } else {
    revelar.forEach((el) => el.classList.add("is-visible"));
  }

  /* Números animados */
  const contadores = $$("[data-contador]");
  const animarContador = (el) => {
    const alvo = Number(el.dataset.contador);
    if (!Number.isFinite(alvo)) return;
    const sufixo = el.dataset.sufixo || "";
    if (reduzirMovimento) {
      el.textContent = `${alvo}${sufixo}`;
      return;
    }
    const duracao = 1400;
    const inicio = performance.now();
    const passo = (agora) => {
      const progresso = Math.min((agora - inicio) / duracao, 1);
      const suavizado = 1 - Math.pow(1 - progresso, 3);
      el.textContent = `${Math.round(alvo * suavizado)}${sufixo}`;
      if (progresso < 1) requestAnimationFrame(passo);
    };
    requestAnimationFrame(passo);
  };
  if (contadores.length) {
    if ("IntersectionObserver" in window && !reduzirMovimento) {
      const observadorNumeros = new IntersectionObserver(
        (entradas) => {
          entradas.forEach((entrada) => {
            if (entrada.isIntersecting) {
              animarContador(entrada.target);
              observadorNumeros.unobserve(entrada.target);
            }
          });
        },
        { threshold: 0.5 }
      );
      contadores.forEach((c) => observadorNumeros.observe(c));
    }
  }

  /* Galeria com lightbox */
  const lightbox = $("[data-lightbox-modal]");
  if (lightbox) {
    const imagem = $("[data-lightbox-img]", lightbox);
    const legenda = $("[data-lightbox-legenda]", lightbox);
    const botaoFechar = $("[data-lightbox-fechar]", lightbox);
    const fechar = () => {
      lightbox.hidden = true;
      document.body.style.overflow = "";
      imagem.removeAttribute("src");
    };
    $$("[data-lightbox]").forEach((botao) => {
      botao.addEventListener("click", () => {
        imagem.src = botao.dataset.lightbox;
        imagem.alt = botao.dataset.legenda || "Fotografia do Colégio Mandumbo";
        legenda.textContent = botao.dataset.legenda || "";
        lightbox.hidden = false;
        document.body.style.overflow = "hidden";
        botaoFechar.focus();
      });
    });
    botaoFechar.addEventListener("click", fechar);
    lightbox.addEventListener("click", (evento) => {
      if (evento.target === lightbox) fechar();
    });
    document.addEventListener("keydown", (evento) => {
      if (evento.key === "Escape" && !lightbox.hidden) fechar();
    });
  }

  /* Ano do rodapé */
  $$("[data-ano]").forEach((el) => {
    el.textContent = String(new Date().getFullYear());
  });
})();
