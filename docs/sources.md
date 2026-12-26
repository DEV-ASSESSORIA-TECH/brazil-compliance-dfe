# Fontes externas

Documentação oficial, bibliotecas e projetos que o app usa ou que orientam o seu desenvolvimento.

## Documentação oficial da NFS-e

| Documento                                                                                                                                                                                            | Assunto                                                                    |
| ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | -------------------------------------------------------------------------- |
| [Documentação de produção](https://www.gov.br/nfse/pt-br/biblioteca/documentacao-tecnica/documentacao-atual)                                                                                         | Esquemas, leiautes 1.01 e 1.02, manuais das APIs e anexos                  |
| [Documentação de produção restrita](https://www.gov.br/nfse/pt-br/biblioteca/documentacao-tecnica/producao-restrita)                                                                                 | O mesmo, para o ambiente de testes                                         |
| [Endereços das APIs](https://www.gov.br/nfse/pt-br/biblioteca/documentacao-tecnica/apis-prod-restrita-e-producao)                                                                                    | Sefin Nacional (emissão) e ADN (distribuição)                              |
| [Notas técnicas e reforma tributária](https://www.gov.br/nfse/pt-br/biblioteca/documentacao-tecnica/rtc)                                                                                             | NT 008 (DANFSe) e NT 009 (leiaute 1.02, com IBS e CBS)                     |
| [NFS-e no Simples Nacional](https://www.gov.br/receitafederal/pt-br/assuntos/noticias/2026/agosto/simples-nacional-nfs-e-nacional-sera-obrigatoria-para-me-e-epp-a-partir-de-1o-de-novembro-de-2026) | Obrigação do Emissor Nacional, na web ou por API (Resolução CGSN 191/2026) |

As leis e os dados cadastrais estão nas [fontes do Brazil Compliance](https://dev-assessoria-tech.github.io/brazil-compliance/sources/).

- O leiaute 1.01 [será desligado, sem data definida](https://www.gov.br/nfse/pt-br/noticias/releases-1-2-e-3-da-nota-tecnica-009-entram-em-producao-em-07-de-dezembro). O 1.02 usa endereços próprios.
- A API do governo que gerava o DANFSe está suspensa: a NT 008 deixa o PDF a cargo de cada sistema.

## Bibliotecas

Usada pelo app: [frappe-provisioning](https://github.com/DEV-ASSESSORIA-TECH/frappe-provisioning), que cria os campos customizados; veja [provisionamento](provisioning.md).

Avaliadas com as dependências do Frappe v16.66 em Python 3.14. Uma biblioteca só entra no `pyproject.toml` junto com o código que a usa.

| Biblioteca                                                                                         | Licença    | Avaliação                                                                                                                          |
| -------------------------------------------------------------------------------------------------- | ---------- | ---------------------------------------------------------------------------------------------------------------------------------- |
| [cryptography](https://github.com/pyca/cryptography) e [requests](https://github.com/psf/requests) | Apache-2.0 | Adequadas para o certificado e a conexão; acompanham o Frappe                                                                      |
| [signxml](https://github.com/XML-Security/signxml) 5.6                                             | Apache-2.0 | Adequada: assina e verifica uma DPS com certificado de teste                                                                       |
| [BrazilFiscalReport](https://github.com/Engenere/BrazilFiscalReport) 1.6                           | LGPL-3.0   | Adequada para o DANFSe com IBS e CBS; falta conferir com a NT 008                                                                  |
| [xsdata](https://github.com/tefra/xsdata)                                                          | MIT        | Candidata a gerar as classes da DPS a partir do esquema oficial 1.02; falta testar                                                 |
| [nfelib](https://github.com/akretion/nfelib) 3.4                                                   | MIT        | Candidata para a NF-e. Na NFS-e só tem o leiaute 1.01, e o cliente HTTP grava a chave privada num arquivo temporário que não apaga |

Avaliadas e não usadas:

| Biblioteca                                                                                                                                | Motivo                                                                                                              |
| ----------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------- |
| [erpbrasil.assinatura](https://github.com/erpbrasil/erpbrasil.assinatura) e [erpbrasil.edoc](https://github.com/erpbrasil/erpbrasil.edoc) | As versões atuais exigem um `pyOpenSSL` incompatível com o Frappe v16, e o instalador escolhe uma antiga sem avisar |
| [pynfse-nacional](https://github.com/roberto-mello/pynfse-nacional)                                                                       | Licença AGPL                                                                                                        |
| [nfse_nacional](https://github.com/mupisystems/nfse_nacional)                                                                             | Uma única versão publicada                                                                                          |

## Projetos de referência

Nenhum é dependência do app.

| Projeto                                                                | Referência para                          |
| ---------------------------------------------------------------------- | ---------------------------------------- |
| [India Compliance](https://github.com/resilient-tech/india-compliance) | Documentos fiscais eletrônicos no Frappe |
| [OCA/l10n-brazil](https://github.com/OCA/l10n-brazil)                  | Modelagem fiscal brasileira, no Odoo     |
| [ERPNext Fiscal BR](https://github.com/brunoobueno/erpnext_fiscal_br)  | NF-e e NFC-e no ERPNext v15              |
