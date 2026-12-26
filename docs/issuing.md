# Emissão

Um documento fiscal emitido recebe série e número no envio, vai ao provedor e volta autorizado ou rejeitado.

<div class="admonition warning" markdown>
<p class="admonition-title">Só simulação</p>

O único provedor é o **Simulado**. Ele não usa internet nem certificado, só funciona no ambiente de **Testes**, e a chave de acesso que devolve é fictícia.

</div>

## Configurar a empresa

1. Abra **Configuração de Emissão** no menu **BR**, a partir do Brazil Compliance 0.13.0, ou pela busca, e crie um registro.
1. Escolha a empresa, o tipo de documento e o ambiente. Cada combinação tem um só registro.
1. Informe a **Série** e o **Próximo Número**. Se a empresa já emite em outro sistema, continue do número seguinte ao último de lá, ou use outra série.
1. Escolha o provedor e a resposta simulada, e salve.

![Configuração de Emissão com série, próximo número, provedor e resposta simulada](assets/screenshots/issuing-settings.png){ width="700" }

| Resposta simulada | O que acontece no envio                                               | Na consulta de um documento pendente |
| ----------------- | --------------------------------------------------------------------- | ------------------------------------ |
| Autorizar         | O documento é autorizado                                              | Autorizado                           |
| Rejeitar          | O documento volta para correção, com o código `SIM001`                | Rejeitado                            |
| Sem resposta      | O provedor recebe, mas a resposta se perde: o documento fica pendente | Autorizado                           |
| Não Recebido      | O documento não chega ao provedor e fica pendente                     | Não encontrado                       |

## Enviar, consultar e cancelar

Os botões aparecem no documento emitido quando a empresa tem a configuração do tipo e do ambiente dele.

| Botão                         | Situação do documento  | O que faz                                                        |
| ----------------------------- | ---------------------- | ---------------------------------------------------------------- |
| **Enviar**                    | Rascunho ou Rejeitado  | Numera e envia                                                   |
| **Consultar Situação**        | Pendente ou Autorizado | Pergunta ao provedor o que aconteceu                             |
| **Enviar Novamente**          | Pendente               | Consulta e só reenvia se o provedor disser que não recebeu       |
| **Cancelar Documento Fiscal** | Autorizado             | Pede o motivo, de 15 a 255 caracteres, e solicita o cancelamento |

![Documento fiscal autorizado, com os botões de consulta e cancelamento, a série, o número e a chave](assets/screenshots/fiscal-document-authorized.png){ width="700" }

O cancelamento não altera a fatura. Se o provedor o recusar ou não responder, o documento continua **Autorizado**, e o pedido fica em **Eventos**.

## Numeração

- O número vem no primeiro envio. Excluir um rascunho não deixa falha na sequência.
- Um documento rejeitado mantém o número no novo envio, mesmo que a série da configuração tenha mudado. Ele também mantém a empresa, o tipo e o ambiente.
- A sequência é do CNPJ, não da empresa: duas empresas com o mesmo CNPJ não usam a mesma série. Se o CNPJ da empresa mudar, confira e salve a configuração antes do próximo envio; um documento já numerado não muda de CNPJ.
- Um número já usado é recusado na configuração, e o banco de dados impede a repetição.

| Tipo         | Série     | Número            |
| ------------ | --------- | ----------------- |
| NFS-e (DPS)  | 0 a 89999 | Até 15 algarismos |
| NF-e e NFC-e | 0 a 999   | Até 9 algarismos  |

## Permissões

System Manager e Accounts Manager alteram a configuração; Accounts User e Auditor a consultam. Envia, consulta e cancela quem pode alterar o documento fiscal.

## Detalhes técnicos

```python
from brazil_compliance_dfe import issuing

issuing.issue(name)  # devolve a situação do documento
issuing.query(name)
issuing.cancel(name, reason="...")
```

As três também atendem a API REST, por `POST` em `/api/method/brazil_compliance_dfe.issuing.<função>`. `issue` e `cancel` fazem commit antes de chamar o provedor: não as use dentro de uma transação que ainda possa ser desfeita.

1. O que vai ser pedido é gravado, com o número, antes da chamada. Se o servidor cair, o documento fica **Pendente**.
1. O documento fica travado durante a chamada, que é feita uma só vez.
1. Sem resposta, o provedor é consultado antes de qualquer nova tentativa.

Um deadlock no banco repete só a gravação, nunca a chamada.

Um provedor novo é uma classe de `Provider`, em `brazil_compliance_dfe/providers/`, com `issue`, `query` e `cancel`. Cada método devolve um `Answer` ou levanta `NoAnswer`. A classe entra em `PROVIDERS` e nas opções do campo `provider` de `BR Issuing Settings` e `BR Fiscal Document`.
