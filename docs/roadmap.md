# Roadmap

Funcionalidades do app, o estado de cada uma, do que dependem e o critério de aceite. Funcionalidade que ainda não existe aparece apenas aqui.

| Estado     | Significado                                                        |
| ---------- | ------------------------------------------------------------------ |
| Pendente   | Não implementada.                                                  |
| Parcial    | Parte implementada ou aguardando a verificação descrita no aceite. |
| Em revisão | Implementada e documentada, aguardando confirmação.                |
| Completo   | Confirmada. Só muda para este estado após a confirmação.           |

A coluna Dependências cita outras funcionalidades deste roadmap ou de outro projeto. O aceite descreve o comportamento verificável que encerra a funcionalidade. O estado muda no mesmo commit que implementa ou altera a funcionalidade.

## Versões

A ordem segue as dependências, sem datas. A primeira integração é a API nacional da NFS-e, só no ambiente de testes do governo até a [liberação para produção](#nfs-e).

| Versão | Entrega                                                                                  |
| ------ | ---------------------------------------------------------------------------------------- |
| v0.1.0 | Base: documento fiscal, numeração, fila, reprocessamento, XML e PDF, e provedor simulado |
| v0.2.0 | Várias NFS-e por fatura: um rascunho para cada serviço, ainda com o provedor simulado    |
| v0.3.0 | NFS-e pela API nacional, no ambiente de testes do governo                                |
| v0.4.0 | NFS-e recebidas e conciliação com compras                                                |

As NFS-e recebidas não dependem do IBS e da CBS: podem vir antes da emissão se o [Brazil Compliance](https://dev-assessoria-tech.github.io/brazil-compliance/roadmap/) ainda não os tiver.

## Projeto

| Funcionalidade                    | Estado     | Dependências | Aceite                                                                                                                                   |
| --------------------------------- | ---------- | ------------ | ---------------------------------------------------------------------------------------------------------------------------------------- |
| Estrutura do app e do repositório | Em revisão | —            | O app instala num site novo com o Brazil Compliance, os manifestos convergem, e o CI verifica código, pacote, documentação e instalação. |

## Base

| Funcionalidade                            | Estado     | Dependências                                                 | Aceite                                                                                                                                                                   |
| ----------------------------------------- | ---------- | ------------------------------------------------------------ | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| Documento fiscal                          | Em revisão | —                                                            | Cada documento tem estado, chave, eventos, tributos (com lugar para IBS e CBS) e vínculo com a Sales Invoice, sem depender do formato de um provedor.                    |
| Várias NFS-e por fatura                   | Em revisão | Documento fiscal, Brazil Compliance: fatura com várias NFS-e | Uma fatura com serviços de códigos diferentes tem um documento por serviço, cada um com seus itens, ISS, número e situação; rejeitar ou cancelar um não afeta os outros. |
| Numeração                                 | Em revisão | Documento fiscal                                             | Cada empresa tem série e número por ambiente, sem repetição em envios simultâneos; reenviar o mesmo documento mantém o número.                                           |
| Adaptador de provedor e provedor simulado | Em revisão | Documento fiscal                                             | Emissão, rejeição, consulta e cancelamento são testados sem rede e sem certificado.                                                                                      |
| Fila e reprocessamento                    | Em revisão | Documento fiscal, numeração                                  | O envio roda em segundo plano, a falha fica visível, e reprocessar nunca emite a mesma nota duas vezes.                                                                  |
| XML e PDF                                 | Em revisão | Documento fiscal                                             | Os arquivos ficam anexados ao documento, privados, e o XML autorizado não é alterado.                                                                                    |

## NFS-e

| Funcionalidade               | Estado   | Dependências                                                          | Aceite                                                                                                                                                                |
| ---------------------------- | -------- | --------------------------------------------------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Certificado digital          | Pendente | —                                                                     | Cada empresa tem o seu certificado A1, guardado cifrado, nunca como anexo, sem exposição na API, nos logs nem em arquivos temporários, com aviso antes do vencimento. |
| DPS no leiaute 1.02          | Pendente | Documento fiscal, numeração                                           | A DPS gerada da Sales Invoice é válida no esquema oficial, sem rede.                                                                                                  |
| Retenções federais por NFS-e | Pendente | DPS no leiaute 1.02, várias NFS-e por fatura                          | As retenções calculadas para a fatura são divididas entre as suas NFS-e, e a soma é exata em centavos.                                                                |
| IBS e CBS na DPS             | Pendente | DPS no leiaute 1.02, Brazil Compliance: IBS e CBS no Item e na fatura | A classificação, os indicadores e os regimes da fatura vão para a DPS conforme a data e o regime da empresa.                                                          |
| Emissão pela API nacional    | Pendente | Base, certificado digital, DPS no leiaute 1.02, IBS e CBS na DPS      | A DPS é assinada e autorizada no ambiente de testes do governo.                                                                                                       |
| DANFSe                       | Pendente | XML e PDF                                                             | O PDF é gerado pelo app a partir do XML autorizado, no modelo da nota técnica 008.                                                                                    |
| Consulta                     | Pendente | Emissão pela API nacional                                             | Um envio sem resposta é resolvido pela consulta da DPS, sem nova emissão.                                                                                             |
| Cancelamento e substituição  | Pendente | Emissão pela API nacional                                             | Os eventos são registrados na API nacional e refletidos no documento e na Sales Invoice.                                                                              |
| Liberação para produção      | Pendente | Emissão, consulta, cancelamento e substituição, DANFSe                | Cada empresa começa no ambiente de testes; a produção é liberada por empresa, por decisão explícita.                                                                  |
| NFS-e recebidas              | Pendente | Base, certificado digital                                             | As notas em que a empresa é tomadora são importadas e ligadas ao Supplier e à Purchase Invoice.                                                                       |

A cobrança do IBS e da CBS começa em 1º de março de 2027, [por acordo homologado no STF](https://lefosse.com/noticias/alerta/stf-homologa-acordo-e-adia-para-1-de-marco-de-2027-o-inicio-da-cobranca-da-cbs-do-ibs-e-do-imposto-seletivo).

## Sem versão definida

| Funcionalidade               | Estado   | Dependências                             | Aceite                                                                                            |
| ---------------------------- | -------- | ---------------------------------------- | ------------------------------------------------------------------------------------------------- |
| Outros provedores de NFS-e   | Pendente | Base                                     | Um município fora da API nacional é atendido por outro adaptador, sem mudar as regras de negócio. |
| NF-e e NFC-e                 | Pendente | Base, Brazil Compliance: NCM, CEST, ICMS | Emissão, cancelamento e carta de correção de notas de produto.                                    |
| Manifestação do destinatário | Pendente | NF-e e NFC-e                             | A empresa registra a manifestação das NF-e recebidas.                                             |
