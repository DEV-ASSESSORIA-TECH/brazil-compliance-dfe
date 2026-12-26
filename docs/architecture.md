# Arquitetura

O app é instalado sobre o ERPNext e o [ERPNext Brazil](https://dev-assessoria-tech.github.io/erpnext-brazil/), que fornece os cadastros, as classificações e os impostos.

```mermaid
flowchart LR
  subgraph fiscal["erpnext_brazil_fiscal"]
    hooks["hooks.py"]
    provisioning["provisioning.py"]
    manifests["manifests/*.json"]
  end
  brazil["erpnext_brazil<br/>cadastros e impostos"]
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

| Arquivo                                 | Responsabilidade                                                                           | Documentação                       |
| --------------------------------------- | ------------------------------------------------------------------------------------------ | ---------------------------------- |
| `erpnext_brazil_fiscal/hooks.py`        | Declara os apps exigidos, os hooks de instalação e migração e `provisioning_manifests`.    | —                                  |
| `erpnext_brazil_fiscal/provisioning.py` | Aplica os manifestos do app, com lock, commit e rollback.                                  | [Provisionamento](provisioning.md) |
| `erpnext_brazil_fiscal/manifests/`      | Declara os campos que o app acrescenta a DocTypes do ERPNext. Nenhum campo está declarado. | [Provisionamento](provisioning.md) |
| `erpnext_brazil_fiscal/brazil_fiscal/`  | Módulo Frappe do app, para os seus DocTypes.                                               | —                                  |
| `erpnext_brazil_fiscal/locale/pt_BR.po` | Traduz os textos do app.                                                                   | —                                  |
| `erpnext_brazil_fiscal/patches.txt`     | Migrações de dados, rodadas no `bench migrate`.                                            | —                                  |

## Princípios

- **O ERPNext Brazil é a fonte dos dados.** Cadastros, códigos e impostos são lidos dele, pelas [funções e campos documentados](https://dev-assessoria-tech.github.io/erpnext-brazil/integrations/). O que faltar é acrescentado lá, não aqui. Ele nunca depende deste app.
- **Provedor isolado.** Cada provedor fica num adaptador. Regras de negócio e DocTypes não conhecem o formato de nenhum provedor.
- **Nunca emitir duas vezes.** Um envio sem resposta é consultado antes de qualquer reenvio.
- **Ambiente de testes por padrão.** Produção é uma decisão explícita, por empresa.
- **Testes sem rede.** Os testes usam um provedor simulado e certificados gerados na hora, nunca reais.
- **Segredos cifrados.** Certificado e senha não aparecem em anexos, logs, respostas da API nem arquivos temporários.
- **Nativo primeiro e servidor primeiro.** Antes de criar algo, procure no Frappe, no ERPNext e no ERPNext Brazil. As regras rodam em Python.

As convenções de código, testes e commits estão no [guia de contribuição](https://github.com/DEV-ASSESSORIA-TECH/erpnext-brazil-fiscal/blob/main/CONTRIBUTING.md).
