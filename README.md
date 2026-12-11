# ERPNext Fiscal

Ciclo de vida dos documentos fiscais brasileiros no ERPNext: emissão, recebimento, eventos e armazenamento.

## Status

Desenvolvimento não iniciado. O repositório não contém código.

## Escopo

| Pertence a este app | Não pertence a este app |
|---|---|
| Documentos fiscais emitidos e recebidos (NF-e, NFC-e, NFS-e) | Cadastros e validações brasileiras ([erpnext-brazil](https://github.com/DEV-ASSESSORIA-TECH/erpnext-brazil)) |
| Eventos: cancelamento, carta de correção | Cálculo de tributos |
| Manifestação do destinatário | Integrações com Helpdesk |
| Conciliação de documentos recebidos com compras | Regras específicas de um cliente |
| Importação de XML | |
| Armazenamento de XML e PDF | |
| Integração com provedores fiscais | |
| Monitoramento, falhas e reprocessamento | |

## Princípios

- Depende do erpnext-brazil para os dados cadastrais e fiscais.
- Cada provedor fiscal fica isolado em um adaptador. As regras de negócio e os DocTypes não dependem do formato de nenhum provedor.
- Um provedor simulado permite desenvolver e testar sem um provedor real.

## Licença

Software proprietário. Todos os direitos reservados a ASSESSORIA TECNOLOGIA E GESTÃO.
