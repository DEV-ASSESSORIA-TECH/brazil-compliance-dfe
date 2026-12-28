# Automação

Verificações e publicações deste repositório, todas no GitHub Actions.

## CI

Roda em pull requests, em pushes na `main`, sob demanda e uma vez por semana.

O job Validation plan (`scripts/ci_plan.py`) compara o commit com a base e liga só os jobs afetados pelos arquivos alterados. A base de um pull request é o ponto em que ele saiu da branch de destino; a de um push na `main`, o último commit aprovado no CI: o que uma execução com falha deixou sem validar entra na seguinte.

| Arquivos alterados                                                                                   | Jobs                                                    |
| ---------------------------------------------------------------------------------------------------- | ------------------------------------------------------- |
| `docs/`, Markdown na raiz, `zensical.toml`, `requirements/docs.txt`                                  | Documentation (o `README.md` também: Package)           |
| `brazil_compliance_dfe/`, `pyproject.toml`                                                           | Linters, Package e os dois jobs de servidor             |
| `requirements/server.txt`                                                                            | Os dois jobs de servidor e Upgrade                      |
| `scripts/` e `tests/`                                                                                | Linters, Repository scripts e o job que o script atende |
| `.github/workflows/`, `scripts/ci_plan.py`, `.pre-commit-config.yaml` ou um arquivo não classificado | Todos                                                   |

Os testes de servidor não se repetem para arquivos que já passaram neles. Cada job de servidor aprovado guarda por 14 dias um artefato com a impressão digital dos arquivos que o afetam. Quando ela é a mesma, num commit seguinte do pull request ou na `main` depois do merge, os dois jobs são pulados, e o resumo do plano mostra a execução que os aprovou. Para aproveitar isso, espere o CI do pull request terminar antes do merge. Artefatos de forks não contam; sem resposta do GitHub, os testes rodam.

Execuções agendadas e manuais, um push cuja base não está no histórico (depois de um force push, por exemplo) e um push sem nenhum commit aprovado antes rodam todos os jobs. O pull request do release-please que só altera a versão, o manifesto de release e o `CHANGELOG.md` só roda o job Upgrade, que os pushes na `main` não repetem. O push na `main` depois do merge confere o pacote antes da publicação e pula os testes de servidor, se nada além da versão mudou no código desde o último commit aprovado.

| Job                | O que verifica                                                                                                                                              |
| ------------------ | ----------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Linters            | `pre-commit`: ruff, ruff-format e verificações de JSON, TOML e YAML.                                                                                        |
| Repository scripts | Testes dos scripts em `scripts/`, sem Frappe.                                                                                                               |
| Package            | Constrói o wheel e o sdist e confere versão, licença, dependências, manifestos e traduções empacotados.                                                     |
| Documentation      | Formatação Markdown, links e âncoras locais e o build do site com links estritos.                                                                           |
| Server / embedded  | Instala o app num site novo, que traz o Brazil Compliance pelos apps exigidos, com o frappe-provisioning só como dependência Python e roda todos os testes. |
| Server / app       | O mesmo, com o frappe-provisioning também instalado como app; o `bench provisioning plan` não pode ter escritas.                                            |
| Upgrade            | Atualiza um site com dados da última versão publicada para a nova. Veja [teste de atualização](#teste-de-atualizacao).                                      |
| Coverage           | Na `main`, envia a cobertura dos testes de servidor que o pull request já rodou. Não reprova o CI.                                                          |
| Required checks    | Exige sucesso dos jobs que o plano ligou e que os demais tenham sido pulados.                                                                               |

Os jobs de servidor usam as versões de [compatibilidade](compatibility.md). A execução semanal usa a ponta das branches `version-16` do Frappe e do ERPNext e da `main` do Brazil Compliance. O CI também confere o relatório JUnit: erros, falhas, relatório ausente ou nenhum teste executado reprovam o job mesmo quando o comando retorna 0.

As actions são fixadas por commit, e as ferramentas Python por versão em `requirements/`. O Dependabot propõe atualizações semanais de ambas.

### Teste de atualização

O job Upgrade roda em cada pull request de release, antes do merge, e nas execuções manuais e agendadas. Ele:

1. instala a última versão publicada num site novo, com o Brazil Compliance que ela exigia, e deixa um documento autorizado, um cancelado, um rejeitado e um rascunho, pelo provedor simulado (`scripts/check_upgrade.py`);
1. troca os dois apps pelas versões novas e executa `bench migrate`;
1. compara cada campo dos documentos, dos eventos, da configuração e das faturas com o valor de antes;
1. envia o rejeitado e o rascunho e confere a autorização e a numeração.

Uma diferença reprova o job e aparece no log. Quando a versão muda um valor de propósito, ajuste o script no mesmo pull request da mudança.

### Cobertura de testes

Os dois jobs de servidor medem a cobertura do código Python e a enviam ao [Codecov](https://codecov.io/gh/DEV-ASSESSORIA-TECH/brazil-compliance-dfe), que a mostra num comentário do pull request. Ela é informativa: não reprova o CI, nem quando o envio falha. A execução semanal não a envia.

O envio não usa token, porque o repositório é público e a organização o dispensa no Codecov. A configuração é a mesma para todos os repositórios da organização e fica no painel do Codecov (Settings → Global YAML), não num `codecov.yml`.

## Releases

1. Mensagens em [Conventional Commits](https://www.conventionalcommits.org/) alimentam um PR de release mantido pelo release-please, com a próxima versão e o `CHANGELOG.md` técnico. Cada push na `main` o atualiza, para que o CI dele teste o código atual.
1. O job Validation plan recusa o PR enquanto o [changelog](changelog.md) não tiver a seção da versão, com texto. A data não é exigida. Antes da primeira versão (`0.0.0` no manifesto), nada é exigido.
1. O job Upgrade testa a [atualização](#teste-de-atualizacao) a partir da última versão. Espere a aprovação dele antes do merge: o CI da `main` não o repete.
1. O merge desse PR dispara o CI na `main`.
1. Com o CI aprovado no commit desse merge, o workflow de release cria a tag e a release no GitHub e usa a seção da versão no changelog como texto da release (`scripts/release_notes.py`).
1. O mesmo workflow troca "em preparação" pela data do merge, no horário de Brasília, com um commit na `main`, e o site é publicado de novo.

Se o CI falhar no commit do merge, a release espera: execute de novo essa execução do CI. Se o workflow de release parar no meio, a execução seguinte completa o texto e a data; também dá para executá-lo manualmente na `main`.

O app não é publicado no PyPI: a instalação usa a tag (`bench get-app --branch <tag>`).

## Documentação

O site é construído pelo job Documentation, que só roda quando a documentação muda, e, num push na `main` ou numa execução manual do CI na `main`, publicado no GitHub Pages sem esperar os testes de servidor. Antes de publicar, o deploy confere se a `main` tem documentação mais nova: um build antigo não a substitui. Depois de publicar, verifica por HTTP todas as páginas e os arquivos referenciados.

O GitHub Pages do repositório precisa usar **GitHub Actions** como origem (Settings → Pages → Build and deployment). Sem isso, o passo de configuração do Pages falha e o site não é atualizado; depois de ajustar a origem, execute o CI manualmente na `main` para publicar.

## Acompanhar

Resultados e logs em [GitHub Actions](https://github.com/DEV-ASSESSORIA-TECH/brazil-compliance-dfe/actions); versões em [Releases](https://github.com/DEV-ASSESSORIA-TECH/brazil-compliance-dfe/releases).
