# Arquitetura

O app é instalado sobre o ERPNext e o [Brazil Compliance](https://dev-assessoria-tech.github.io/brazil-compliance/), que fornece os cadastros, as classificações e os impostos.

```mermaid
flowchart LR
  subgraph fiscal["brazil_compliance_dfe"]
    hooks["hooks.py"]
    provisioning["provisioning.py"]
    manifests["manifests/*.json"]
  end
  brazil["brazil_compliance<br/>cadastros e impostos"]
  erpnext["erpnext"]
  fp["frappe-provisioning<br/>(dependência Python)"]
  site[("Site")]

  fiscal -- "required_apps" --> brazil
  brazil --> erpnext
  hooks -- "after_install, after_migrate" --> provisioning
  manifests --> provisioning
  provisioning --> fp
  fp -- "APIs nativas" --> site
```

## Componentes

| Arquivo                                            | Responsabilidade                                                                                                                                    | Documentação                           |
| -------------------------------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------- | -------------------------------------- |
| `brazil_compliance_dfe/hooks.py`                   | Declara os apps exigidos, os hooks de instalação e migração e `provisioning_manifests`.                                                             | —                                      |
| `brazil_compliance_dfe/provisioning.py`            | Aplica os manifestos do app, com lock, commit e rollback.                                                                                           | [Provisionamento](provisioning.md)     |
| `brazil_compliance_dfe/manifests/`                 | Declara os campos que o app acrescenta a DocTypes do ERPNext. Nenhum campo está declarado.                                                          | [Provisionamento](provisioning.md)     |
| `brazil_compliance_dfe/brazil_dfe/`                | Módulo Frappe do app. `BR Fiscal Document` é o registro central. As telas abrem no menu **BR** do Brazil Compliance, pelo hook `brazil_menu_items`. | [Documento fiscal](fiscal-document.md) |
| `brazil_compliance_dfe/numbering.py`               | Séries e números por CNPJ, tipo e ambiente.                                                                                                         | [Emissão](issuing.md)                  |
| `brazil_compliance_dfe/issuing.py`                 | Fila de envio, consulta e cancelamento. É o único que chama os provedores.                                                                          | [Emissão](issuing.md)                  |
| `brazil_compliance_dfe/files.py`                   | XML e PDF do provedor, guardados como anexos privados que não mudam.                                                                                | [Emissão](issuing.md)                  |
| `brazil_compliance_dfe/providers/`                 | Um adaptador por provedor, com a interface em `base.py`. O provedor simulado é o único.                                                             | [Emissão](issuing.md)                  |
| `brazil_compliance_dfe/locale/pt_BR.po`            | Traduz os textos do app.                                                                                                                            | —                                      |
| `brazil_compliance_dfe/patches.txt`                | Migrações de dados, rodadas no `bench migrate`.                                                                                                     | —                                      |
| `brazil_compliance_dfe/public/js/sales_invoice.js` | Botões da Sales Invoice que criam os rascunhos de NFS-e e abrem os documentos dela.                                                                 | [Documento fiscal](fiscal-document.md) |
| `brazil_compliance_dfe/dashboards.py`              | Mostra os documentos fiscais nas conexões da Sales Invoice.                                                                                         | [Documento fiscal](fiscal-document.md) |

## Princípios

- **O Brazil Compliance é a fonte dos dados.** Cadastros, códigos e impostos são lidos dele, pelas [funções e campos documentados](https://dev-assessoria-tech.github.io/brazil-compliance/integrations/). O que faltar é acrescentado lá, não aqui. Ele nunca depende deste app.
- **Provedor isolado.** Cada provedor fica num adaptador. Regras de negócio e DocTypes não conhecem o formato de nenhum provedor.
- **Nunca emitir duas vezes.** Um envio sem resposta é consultado antes de qualquer reenvio.
- **Ambiente de testes por padrão.** Produção é uma decisão explícita, por empresa.
- **Testes sem rede.** Os testes usam um provedor simulado e certificados gerados na hora, nunca reais.
- **Segredos cifrados.** Certificado e senha não aparecem em anexos, logs, respostas da API nem arquivos temporários.
- **Nativo primeiro e servidor primeiro.** Antes de criar algo, procure no Frappe, no ERPNext e no Brazil Compliance. As regras rodam em Python.

As convenções de código, testes e commits estão no [guia de contribuição](https://github.com/DEV-ASSESSORIA-TECH/brazil-compliance-dfe/blob/main/CONTRIBUTING.md).
