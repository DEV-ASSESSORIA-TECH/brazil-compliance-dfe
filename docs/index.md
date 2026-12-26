<h1 class="br-hero">
<svg xmlns="http://www.w3.org/2000/svg" width="850" height="200" viewBox="25 0 850 200" role="img" aria-labelledby="title desc">
  <title id="title">Brazil Compliance DF-e</title>
  <desc id="desc">Um sinal de validação dentro de um documento, em transição do verde para o azul. Documentos fiscais no ERPNext.</desc>
  <defs>
    <linearGradient id="local" x1="0" x2="1"><stop offset=".2" stop-color="#10B981"/><stop offset=".9" stop-color="#3B82F6"/></linearGradient>
    <style>
      .name { fill: #172033; }
      .tagline { fill: #526176; }
      @media (prefers-color-scheme: dark) { .name { fill: #F1F5F9; } .tagline { fill: #94A3B8; } }
    </style>
  </defs>
  <g transform="translate(20 20) scale(1.25)" fill="none">
    <path d="M30 14H76L102 40V114H30Z M47 72L61 86L86 58" stroke="url(#local)" stroke-width="13" stroke-linecap="round" stroke-linejoin="round"/>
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

O app registra o [documento fiscal](fiscal-document.md), com numeração, fila de envio e um [provedor simulado](issuing.md), mas não emite notas de verdade nem busca as recebidas. Ele não tem versão publicada. As funcionalidades previstas estão no [roadmap](roadmap.md).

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
