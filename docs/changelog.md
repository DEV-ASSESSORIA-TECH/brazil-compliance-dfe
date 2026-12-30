# Changelog

O que muda para quem usa o app em cada versão. O que está previsto fica no [roadmap](roadmap.md).

## 0.2.0 - em preparação

Uma fatura com serviços diferentes passa a ter um documento fiscal para cada um. **Esta versão ainda não emite notas de verdade**: o único provedor é o simulado.

### ✨ Novidades

- **Várias NFS-e por fatura:** **Criar > Rascunhos de NFS-e**, na fatura de venda, cria um documento para cada serviço, com os seus itens, valor e ISS. Nada é enviado. [Como criar](fiscal-document.md#criar-a-partir-da-fatura)
- **Documentos a partir da fatura:** **Ver > Documentos Fiscais**, na fatura de venda, abre os documentos dela. [Onde ver](fiscal-document.md#criar-a-partir-da-fatura)
- **Partes do documento em duas colunas:** os dados do parceiro ocupam a largura do formulário, sem espaço vazio. [Ver o documento](fiscal-document.md)
- **Formulários sem comentários e barra lateral:** o documento fiscal e a configuração de emissão mostram só os seus dados. A situação, os eventos e os anexos ficam no próprio documento. [Ver os arquivos](issuing.md#xml-e-pdf)

### ⚠️ Ao atualizar

- **Brazil Compliance 0.17:** atualize os dois apps juntos e rode o `bench migrate` uma vez, depois de trocar os dois. [Ver as versões](compatibility.md)
- **Licença AGPL-3.0:** o app passa da Apache 2.0 para a AGPL-3.0. O uso não muda; quem distribui uma versão modificada, ou a oferece pela rede, precisa disponibilizar o código com a mesma licença. A versão 0.1.0 continua na Apache 2.0. [Ler a licença](https://github.com/DEV-ASSESSORIA-TECH/brazil-compliance-dfe/blob/main/LICENSE)

## 0.1.0 - 26/12/2026

A base dos documentos fiscais no ERPNext, para testar com um provedor simulado. **Esta versão não emite notas de verdade** nem busca as recebidas.

### ✨ Novidades

- **Documento fiscal a partir da fatura:** a NFS-e copia da fatura de venda a empresa, o cliente, os serviços e o ISS, e guarda a situação e o histórico de eventos. [Como criar](fiscal-document.md#criar-a-partir-da-fatura)
- **Documentos recebidos:** podem ser cadastrados à mão ou pela API, com a chave de acesso, o fornecedor e os tributos. [Ver como](fiscal-document.md#documentos-recebidos)
- **Provedor simulado:** teste autorização, rejeição, falta de resposta e cancelamento, sem internet e sem certificado. [Como configurar](issuing.md#configurar-a-empresa)
- **Numeração sem repetição:** cada CNPJ tem a sua sequência por tipo, série e ambiente, e um documento rejeitado mantém o número no novo envio. [Ver as regras](issuing.md#numeracao)
- **Envio em segundo plano:** envie um documento ou até 500 de uma vez pela lista. [Como enviar](issuing.md#enviar-consultar-e-cancelar)
- **Novas tentativas automáticas:** sem resposta, o app consulta o provedor antes de reenviar, para não emitir a mesma nota duas vezes. **Requer atenção** mostra o que depende de você. [Entenda](issuing.md#fila-e-novas-tentativas)
- **XML e PDF guardados:** ficam no documento, privados, e não podem ser alterados nem excluídos. [Ver os arquivos](issuing.md#xml-e-pdf)

### ⚠️ Ao instalar

- O app requer o ERPNext v16 e o Brazil Compliance 0.12, instalado no mesmo site. [Ver as versões](compatibility.md)
- As telas ainda não aparecem no menu **BR**: procure por `Documento Fiscal` e `Configuração de Emissão` na busca.
