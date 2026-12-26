# Glossário

Termos brasileiros e o identificador usado no código. Registre o termo aqui antes de usá-lo no código. Os termos de cadastro e de impostos estão no [glossário do Brazil Compliance](https://dev-assessoria-tech.github.io/brazil-compliance/glossary/) e valem também aqui.

| Termo                    | Identificador        | Significado                                                                               |
| ------------------------ | -------------------- | ----------------------------------------------------------------------------------------- |
| DF-e                     | `dfe`                | Documento Fiscal eletrônico: nome comum de NFS-e, NF-e, NFC-e e outros                    |
| NFS-e                    | `nfse`               | Nota Fiscal de Serviço eletrônica                                                         |
| DPS                      | `dps`                | Declaração de Prestação de Serviços: o documento que o prestador envia para gerar a NFS-e |
| DANFSe                   | `danfse`             | Documento Auxiliar da NFS-e, em PDF                                                       |
| NF-e                     | `nfe`                | Nota Fiscal eletrônica, de produtos                                                       |
| NFC-e                    | `nfce`               | Nota Fiscal de Consumidor eletrônica                                                      |
| Documento fiscal         | `fiscal_document`    | Registro de uma NFS-e, NF-e ou NFC-e no app, emitida ou recebida                          |
| Provedor                 | `provider`           | Serviço que recebe o documento e o autoriza ou rejeita, como a Sefin Nacional             |
| Configuração de emissão  | `issuing_settings`   | Provedor, série e próximo número de uma empresa, por tipo e ambiente                      |
| Série                    | `series`             | Sequência de números de um CNPJ, por tipo de documento e ambiente                         |
| Número                   | `number`             | Posição do documento na série; na NFS-e, o número da DPS                                  |
| Fila de envio            | `queue`              | Documentos à espera da próxima tentativa, em `next_attempt_at`                            |
| CST                      | `cst`                | Código de Situação Tributária                                                             |
| Classificação tributária | `tax_classification` | Código do IBS e da CBS de cada operação (cClassTrib)                                      |
| Chave de acesso          | `access_key`         | Identificador nacional do documento autorizado                                            |
| Sefin Nacional           | `sefin`              | Sistema nacional que recebe a DPS e gera a NFS-e                                          |
| ADN                      | `adn`                | Ambiente de Dados Nacional, que distribui as NFS-e aos envolvidos                         |
| NSU                      | `nsu`                | Número Sequencial Único de um documento distribuído pelo ADN                              |
| Ambiente de testes       | `test`               | Produção restrita do governo: documentos sem validade jurídica                            |
| Certificado A1           | `certificate`        | Certificado digital em arquivo, que assina e identifica a empresa                         |
