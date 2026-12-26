# Provisionamento

Os campos que o app acrescenta a DocTypes do ERPNext são declarados em JSON, em `brazil_compliance_dfe/manifests/`, e aplicados pelo [frappe-provisioning](https://github.com/DEV-ASSESSORIA-TECH/frappe-provisioning), que vem como dependência Python. A instalação e todo `bench migrate` os aplicam; não há comando extra.

O funcionamento é o mesmo do [Brazil Compliance](https://dev-assessoria-tech.github.io/brazil-compliance/provisioning/), inclusive com o frappe-provisioning instalado como app e com o registro de dono. Cada app aplica só os seus manifestos.

| Ação                                                         | Comando                                                                |
| ------------------------------------------------------------ | ---------------------------------------------------------------------- |
| Ver as diferenças entre os manifestos e o site, sem escrever | `bench --site <site> execute brazil_compliance_dfe.provisioning.plan`  |
| Aplicar sem rodar o `migrate`                                | `bench --site <site> execute brazil_compliance_dfe.provisioning.apply` |

Um campo tem um único app dono. Antes de declarar um, confira os [campos do Brazil Compliance](https://dev-assessoria-tech.github.io/brazil-compliance/custom-fields/): os dois apps usam o prefixo `br_`.
