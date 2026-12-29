# Emissão

Um documento fiscal emitido recebe série e número no envio, entra numa fila, vai ao provedor em segundo plano e volta autorizado ou rejeitado.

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

| Botão                         | Situação do documento    | O que faz                                                        |
| ----------------------------- | ------------------------ | ---------------------------------------------------------------- |
| **Enviar**                    | Rascunho ou Rejeitado    | Numera e põe na fila. A tela se atualiza quando a resposta chega |
| **Consultar Situação**        | Já enviado ou Autorizado | Pergunta ao provedor o que aconteceu                             |
| **Enviar Novamente**          | Pendente                 | Faz a próxima tentativa agora, sem esperar o horário dela        |
| **Cancelar Documento Fiscal** | Autorizado               | Pede o motivo, de 15 a 255 caracteres, e solicita o cancelamento |

![Documento fiscal autorizado, com os botões de consulta e cancelamento, a série, o número e a chave](assets/screenshots/fiscal-document-authorized.png){ width="700" }

Para enviar vários, marque-os na lista e escolha **Ações > Enviar**, até 500 por vez. Um documento recusado não impede os outros.

A consulta e o cancelamento são feitos na hora. O cancelamento não altera a fatura. Se o provedor o recusar ou não responder, o documento continua **Autorizado**, e o pedido fica em **Eventos**.

## Fila e novas tentativas

Um documento **Pendente** está na fila ou espera uma resposta. Quando o provedor não responde, ou acontece um erro inesperado, o app tenta de novo sozinho:

- As tentativas esperam 1, 5, 15 e 60 minutos, e depois 6 horas, por cerca de um dia. Uma rotina que roda a cada 5 minutos inicia as que venceram.
- Se o provedor pode ter recebido o documento, ele é consultado primeiro. O reenvio só acontece quando ele diz que não recebeu, com o mesmo número.
- Uma rejeição não é repetida: corrija o documento e envie de novo.
- Um cancelamento sem resposta é só consultado. O app nunca pede um cancelamento sozinho.

O documento mostra o último erro, as tentativas sem sucesso e o horário da próxima.

![Documento pendente, com o último erro, as tentativas e o horário da próxima](assets/screenshots/fiscal-document-queue.png){ width="700" }

**Requer atenção** marca os documentos que dependem de alguém: os rejeitados, os que esgotaram as tentativas e os que tiveram o cancelamento perdido. Há um filtro na lista, e quem enviou recebe uma notificação do Frappe.

Os processos em segundo plano do Frappe precisam estar ativos. Se pararem, os documentos ficam **Pendentes** e são enviados quando eles voltarem.

## XML e PDF

O XML autorizado e o PDF ficam na seção **Arquivos** do documento. O XML do cancelamento é guardado ao lado do autorizado, sem substituí-lo.

![Seção Arquivos de um documento cancelado, com o XML autorizado, o XML do cancelamento e o PDF](assets/screenshots/fiscal-document-files.png){ width="700" }

- Os arquivos são privados: só os abre quem pode ler o documento.
- Eles não podem ser alterados, excluídos nem publicados. Uma consulta que devolva outro XML não troca o original. Uma cópia anexada em outro lugar também não pode ser tornada pública, porque o Frappe guarda conteúdos iguais num só arquivo.
- Se o disco falhar, o documento mantém a situação, **Autorizado** ou **Cancelado**, e é marcado com **Requer atenção**. **Consultar Situação** busca os arquivos de novo.

Num documento cancelado, esse botão só aparece se faltar um dos XML.

Os arquivos do provedor simulado são fictícios: o XML não segue o leiaute oficial, e o PDF traz "sem valor fiscal".

Outros anexos são aceitos em qualquer documento fiscal já salvo, desde que privados. **Anexos**, no próprio formulário, lista todos e inclui novos.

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

issuing.issue(name)  # põe na fila e devolve "Pending"
issuing.issue_many(names)  # devolve quantos entraram na fila e os erros por documento
issuing.query(name)
issuing.cancel(name, reason="...")
```

As quatro também atendem a API REST, por `POST` em `/api/method/brazil_compliance_dfe.issuing.<função>`. `issue_many` e `cancel` fazem commit, e um deadlock em `issue` desfaz a transação: não as use dentro de uma transação que ainda possa ser desfeita.

1. A fila é o campo `next_attempt_at` do documento, não o Redis. O job `process` faz uma tentativa, e `enqueue_due` recria os jobs perdidos.
1. O que vai ser pedido é gravado, com o número, antes da chamada. O evento **Na Fila** diz que o provedor ainda não foi chamado; **Enviado**, que pode ter sido.
1. O documento fica travado durante a chamada, que é feita uma só vez.
1. Sem resposta, o provedor é consultado antes de qualquer nova tentativa.

Um deadlock no banco repete só a gravação, nunca a chamada. Os detalhes de um erro inesperado ficam só no Error Log.

Os arquivos são registros `File`, ligados aos campos `xml_file`, `pdf_file` e `cancellation_xml_file` do documento, e são gravados junto com a resposta.

Um provedor novo é uma classe de `Provider`, em `brazil_compliance_dfe/providers/`, com `issue`, `query` e `cancel`. Cada método devolve um `Answer`, com o XML e o PDF em bytes, como vieram, ou levanta `NoAnswer`. A classe entra em `PROVIDERS` e nas opções do campo `provider` de `BR Issuing Settings` e `BR Fiscal Document`.
