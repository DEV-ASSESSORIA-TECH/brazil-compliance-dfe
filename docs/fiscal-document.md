# Documento fiscal

O **Documento Fiscal** (`BR Fiscal Document`) registra cada NFS-e, NF-e ou NFC-e de uma empresa, emitida ou recebida, sem depender do formato de um provedor.

<div class="admonition warning" markdown>
<p class="admonition-title">Sem valor fiscal</p>

O único provedor é o [simulado](issuing.md), que não emite notas de verdade.

</div>

## Criar a partir da fatura

1. Abra uma fatura de venda já enviada.
1. Em **Conexões**, no grupo **Documentos Fiscais**, clique em **+**.
1. Salve. O documento copia da fatura a empresa, o cliente, os serviços e o ISS.

![Aba Conexões da fatura de venda, com o grupo Documentos Fiscais](assets/screenshots/sales-invoice-connections.png){ width="700" }

A fatura precisa ter itens com exatamente um [código de tributação nacional](https://dev-assessoria-tech.github.io/brazil-compliance/services/), como a NFS-e exige. Itens sem o código ficam de fora. Devoluções e faturas de abertura não são aceitas. Enviar a fatura não cria o documento, e cancelar a fatura não o cancela.

Enquanto o documento está em **Rascunho** ou **Rejeitado**, cada gravação copia os dados de novo. Depois do envio, uma mudança no cadastro não altera o documento.

A lista fica no menu **BR**, em **Documentos Fiscais**, a partir do Brazil Compliance 0.13.0. Em qualquer versão, procure por `Documento Fiscal` na busca.

Para enviar, consultar e cancelar, veja [Emissão](issuing.md).

## Situações

```mermaid
stateDiagram-v2
  state "Rascunho" as Draft
  state "Pendente" as Pending
  state "Autorizado" as Authorized
  state "Rejeitado" as Rejected
  state "Cancelado" as Cancelled
  state "Substituído" as Replaced
  [*] --> Draft
  Draft --> Pending: envio
  Pending --> Authorized
  Pending --> Rejected
  Rejected --> Pending: novo envio
  Authorized --> Cancelled
  Authorized --> Replaced
```

| Situação    | Significado                                    | Pode alterar | Pode excluir |
| ----------- | ---------------------------------------------- | ------------ | ------------ |
| Rascunho    | Ainda não enviado                              | Sim          | Sim          |
| Pendente    | Na fila ou enviado, sem resposta definitiva    | Não          | Não          |
| Autorizado  | Válido, com chave de acesso                    | Não          | Não          |
| Rejeitado   | Recusado; pode ser corrigido e enviado de novo | Sim          | Não          |
| Cancelado   | Cancelado depois de autorizado                 | Não          | Não          |
| Substituído | Trocado por outro documento                    | Não          | Não          |

Cada mudança de situação fica em **Eventos**, com data, usuário, código e mensagem da resposta. A situação, a série, o número, a chave de acesso, os eventos e os [arquivos](issuing.md#xml-e-pdf) não são alterados manualmente, nem pela API.

Uma fatura tem um só documento por tipo e ambiente. Outro só é aceito depois que o anterior é cancelado ou substituído.

## Ambiente

O documento começa no ambiente de **Testes**, sem valor jurídico. **Produção** é uma escolha em cada documento, e nenhum provedor a atende.

## Documentos recebidos

Com o sentido **Recebido**, o documento é cadastrado à mão ou pela API, com a chave de acesso, o fornecedor, os itens e os tributos. Ele já entra como **Autorizado** e não pode ser alterado depois. A mesma chave é aceita uma vez por empresa. O XML e o PDF podem ser incluídos em **Anexos**, no próprio formulário, sempre privados.

## Tributos

Cada tributo é uma linha, com base, alíquota, valor e retenção. O CST e a classificação tributária servem ao IBS e à CBS. O app não calcula tributos: a NFS-e copia o ISS que o [Brazil Compliance](https://dev-assessoria-tech.github.io/brazil-compliance/iss-calculation/) calculou na fatura.

## Permissões

| Papel                            | Acesso                   |
| -------------------------------- | ------------------------ |
| System Manager, Accounts Manager | Criar, alterar e excluir |
| Accounts User                    | Criar e alterar          |
| Auditor                          | Consultar                |

## Detalhes técnicos

Os valores estão na moeda da empresa. Em Python, a situação muda só por `set_status`, que valida a transição, registra o evento e grava:

```python
doc = frappe.get_doc("BR Fiscal Document", name)
doc.set_status("Pending")  # recebe a série e o número e entra na fila
doc.set_status("Rejected", code="E0014", message="...")
```

`set_status` trava o documento e recusa uma cópia desatualizada: de duas chamadas simultâneas, só uma é aceita. Ele não faz commit nem chama o provedor: para isso, use as [funções de emissão](issuing.md#detalhes-tecnicos).

A chave segue o formato dos esquemas da NFS-e 1.02: 50 caracteres na NFS-e e 44 na NF-e e na NFC-e, com CNPJ alfanumérico. O dígito verificador não é conferido.

Código em `brazil_compliance_dfe/brazil_dfe/doctype/br_fiscal_document/`; a conexão na fatura, em `brazil_compliance_dfe/dashboards.py`.
