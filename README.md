<h1 align="center">
  <img src="docs/assets/brand/wordmark.svg" alt="Brazil Compliance DF-e — Documentos fiscais no ERPNext" width="600">
</h1>

<p align="center">
  <a href="https://github.com/DEV-ASSESSORIA-TECH/brazil-compliance-dfe/releases"><img src="https://img.shields.io/github/v/release/DEV-ASSESSORIA-TECH/brazil-compliance-dfe?label=release&color=1D4ED8" alt="Última release"></a>
  <a href="https://github.com/DEV-ASSESSORIA-TECH/brazil-compliance-dfe/actions/workflows/ci.yml"><img src="https://github.com/DEV-ASSESSORIA-TECH/brazil-compliance-dfe/actions/workflows/ci.yml/badge.svg?branch=main" alt="CI da branch main"></a>
  <a href="https://codecov.io/gh/DEV-ASSESSORIA-TECH/brazil-compliance-dfe"><img src="https://codecov.io/gh/DEV-ASSESSORIA-TECH/brazil-compliance-dfe/graph/badge.svg?branch=main" alt="Cobertura de testes da branch main"></a>
  <img src="https://img.shields.io/badge/ERPNext-v16-1D4ED8" alt="ERPNext v16">
  <a href="LICENSE"><img src="https://img.shields.io/badge/License-AGPL--3.0-1D4ED8" alt="Licença AGPL-3.0"></a>
</p>

O **Brazil Compliance DF-e** cuida dos documentos fiscais eletrônicos brasileiros no ERPNext. Ele completa o [Brazil Compliance](https://github.com/DEV-ASSESSORIA-TECH/brazil-compliance), que prepara os cadastros e os impostos.

[Roadmap](https://dev-assessoria-tech.github.io/brazil-compliance-dfe/roadmap/) · [Documentação](https://dev-assessoria-tech.github.io/brazil-compliance-dfe/) · [Contribuir](CONTRIBUTING.md)

## Status

**Em desenvolvimento. O app não emite nem recebe documentos fiscais.** O app já registra o [documento fiscal](https://dev-assessoria-tech.github.io/brazil-compliance-dfe/fiscal-document/) a partir da fatura, um para cada NFS-e, com situações, eventos, numeração, fila de envio e um [provedor simulado](https://dev-assessoria-tech.github.io/brazil-compliance-dfe/issuing/), só para testes. O [roadmap](https://dev-assessoria-tech.github.io/brazil-compliance-dfe/roadmap/) lista o que será entregue.

## Instalação para desenvolvimento

Use um Bench com **Frappe v16**, **ERPNext v16**, **Python 3.14** e **MariaDB**, e um site de teste. Os comandos e as versões estão no [guia de contribuição](CONTRIBUTING.md#ambiente-de-desenvolvimento) e na [compatibilidade](https://dev-assessoria-tech.github.io/brazil-compliance-dfe/compatibility/).

## Escopo

O app cobre emissão, recebimento, eventos e guarda de documentos fiscais. Cadastros, validações e cálculo de tributos ficam no Brazil Compliance. [Escopo completo](https://dev-assessoria-tech.github.io/brazil-compliance-dfe/#escopo)

## Mantenedor e créditos

**Mantenedor principal:** [Guilherme Garcia (@GUILHERME-GARCIATECH)](https://github.com/GUILHERME-GARCIATECH).

[Organização](https://github.com/DEV-ASSESSORIA-TECH) · [Contribuidores](https://github.com/DEV-ASSESSORIA-TECH/brazil-compliance-dfe/graphs/contributors)

[Política de segurança](SECURITY.md) · [Código de conduta](CODE_OF_CONDUCT.md) · [Licença AGPL-3.0](LICENSE)
