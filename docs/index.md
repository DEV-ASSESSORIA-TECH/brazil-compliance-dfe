<h1 class="br-hero">
<svg xmlns="http://www.w3.org/2000/svg" width="850" height="200" viewBox="25 0 850 200" role="img" aria-labelledby="title desc">
  <title id="title">Brazil Compliance DF-e</title>
  <desc id="desc">Um documento com a ponta dobrada, em azul e branco. Documentos fiscais no ERPNext.</desc>
  <style>
    .name { fill: #172033; }
    .tagline { fill: #526176; }
    @media (prefers-color-scheme: dark) { .name { fill: #F1F5F9; } .tagline { fill: #94A3B8; } }
  </style>
  <g transform="translate(25 22) scale(5.571)" fill="none">
    <rect width="28" height="28" rx="7" fill="#1D4ED8"/>
    <path d="M8 5H13.6V11.4H20V23H8Z" fill="#fff" stroke="#fff" stroke-width="2" stroke-linejoin="round"/>
    <path d="M16.8 4.8L20.2 8.2H16.8Z" fill="#fff" stroke="#fff" stroke-width="1.6" stroke-linejoin="round"/>
    <path d="M10.5 15.4H17.5M10.5 19.3H15" stroke="#1D4ED8" stroke-width="2" stroke-linecap="round"/>
  </g>
  <g font-family="Inter, Arial, sans-serif">
    <text class="name" x="218" y="97" font-size="54" font-weight="700" letter-spacing="-1.8">Brazil Compliance DF-e</text>
    <text class="tagline" x="220" y="140" font-size="24" font-weight="400">Documentos fiscais no ERPNext.</text>
  </g>
</svg>
</h1>

Documentos fiscais eletrônicos brasileiros no ERPNext: emissão, recebimento, eventos e guarda.

Para o [ERPNext v16](compatibility.md), junto com o [Brazil Compliance](https://dev-assessoria-tech.github.io/brazil-compliance/), que prepara os cadastros e os impostos.

<div class="admonition warning" markdown>
<p class="admonition-title">Em desenvolvimento</p>

O app registra o [documento fiscal](fiscal-document.md), com numeração, fila de envio e um [provedor simulado](issuing.md), mas não emite notas de verdade nem busca as recebidas. As funcionalidades previstas estão no [roadmap](roadmap.md).

</div>

[Roadmap](roadmap.md){ .md-button .md-button--primary } [GitHub](https://github.com/DEV-ASSESSORIA-TECH/brazil-compliance-dfe){ .md-button }

## Escopo

| Pertence a este app                                          | Não pertence a este app                                                                                              |
| ------------------------------------------------------------ | -------------------------------------------------------------------------------------------------------------------- |
| Documentos fiscais emitidos e recebidos (NFS-e, NF-e, NFC-e) | Cadastros e validações brasileiras, no [Brazil Compliance](https://dev-assessoria-tech.github.io/brazil-compliance/) |
| Eventos: cancelamento, substituição, carta de correção       | Cálculo de tributos, no Brazil Compliance                                                                            |
| Manifestação do destinatário                                 | Integrações com Helpdesk                                                                                             |
| Conciliação de documentos recebidos com compras              | Regras específicas de um cliente                                                                                     |
| Importação e guarda de XML e PDF                             |                                                                                                                      |
| Certificados digitais                                        |                                                                                                                      |
| Integração com provedores fiscais                            |                                                                                                                      |
| Monitoramento, falhas e reprocessamento                      |                                                                                                                      |
