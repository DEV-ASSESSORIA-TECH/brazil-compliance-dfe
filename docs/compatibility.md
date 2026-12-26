# Compatibilidade

O app é desenvolvido para o Frappe e o ERPNext v16. Não há suporte a versões anteriores.

## Versões verificadas

O CI instala o app num site novo e roda todos os testes com estas versões:

| Componente          | Versão                                                           |
| ------------------- | ---------------------------------------------------------------- |
| Frappe              | v16.66.0                                                         |
| ERPNext             | v16.63.0                                                         |
| Brazil Compliance   | v0.11.0, instalado como `erpnext_brazil` (aceita `>=0.11,<0.12`) |
| Python              | 3.14                                                             |
| MariaDB             | 11.8                                                             |
| frappe-provisioning | `>=0.6,<0.7` (dependência Python); app coordenador em v0.6.0     |

Uma execução semanal repete a verificação com a ponta das branches `version-16` do Frappe e do ERPNext e da `main` do Brazil Compliance. Os detalhes estão em [automação](automation.md).

## Brazil Compliance e frappe-provisioning

Antes da 1.0, uma versão minor de qualquer um dos dois pode quebrar compatibilidade. Por isso as faixas terminam na próxima minor e são ampliadas só depois de testadas.

Os dois apps dividem o ambiente Python do Bench: a faixa do frappe-provisioning precisa ser a mesma neste app e no Brazil Compliance, e muda nos dois juntos. Para conferir: `env/bin/pip check`.
