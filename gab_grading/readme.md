<div style="text-align: justify;">

# GabGrading: Sistema de Correção de Simulados

## 🚀 Visão Geral do Projeto

O GabGrading é um sistema robusto e intuitivo projetado para o cadastro e gerenciamento eficiente de simulados. Ele permite que professores ou gestores da aplicação organizem seus simulados e os gabaritos das questões de múltipla escolha associadas de forma centralizada. A entidade central do sistema é o `Simulado`, que carrega a posse do usuário, o mecanismo de `soft delete` e é o alvo direto das buscas e filtros. A `Questão` é uma entidade dependente, existindo sempre atrelada a um simulado específico.

O sistema conta com autenticação completa, controle de posse dos dados por usuário e um mecanismo de exclusão reversível (`soft delete`) para preservar a integridade histórica dos registros.

**Foco Atual:** Gerenciamento de simulados e questões, e a correção deles: o usuário cadastra turmas e alunos, lança à mão as respostas de cada aluno em um simulado e o sistema corrige, devolvendo acertos, nota e acertos por componente curricular.
**Expansão Futura:** Ler o cartão-resposta por visão computacional, para que as respostas dos alunos entrem sem digitação. Fica como outro ciclo incremental do sistema.

---

## 🌐 No ar

- **O app:** https://gab-grading.onrender.com
- **A API:** https://corrigeprovas.onrender.com/docs

A API dorme depois de 15 minutos sem uso: o primeiro acesso leva cerca de 1 minuto. O banco é o PostgreSQL gratuito do Render, que não tem backup. Como o sistema foi posto no ar está na seção **Como Colocar no Ar (Docker e Render)**, mais abaixo.

---

## ✨ Funcionalidades Detalhadas

### 🔐 Autenticação e Usuários

*   **Cadastro Seguro:** O e-mail é único no sistema, e as senhas são armazenadas como hash, nunca em texto puro.
*   **Login com JWT:** O login confere o hash da senha e, se correto, emite um token JWT para autenticação.
*   **Controle de Acesso:** Todas as rotas de `Simulado` e `Questão` exigem um token válido; sem ele, a resposta é `401 Unauthorized`.
*   **Posse de Dados:** O `usuario_id` de um `Simulado` ou `Questão` é sempre extraído do token do usuário logado, impedindo a manipulação de dados de outros usuários.
*   **Soft Delete de Usuário:** A exclusão de conta é um `soft delete` (`ativo` passa para `false`). Contas inativas não conseguem logar.

### 📝 Gerenciamento de Simulados (CRUD)

*   **Criação e Edição:** `identificacao` e `data_aplicacao` são campos obrigatórios e não podem ser vazios.
*   **Controle de Posse:** Um usuário só pode listar, ver, editar ou apagar os próprios simulados; tentativas de acesso a simulados de outros usuários resultam em `404 Not Found`: o simulado de outra pessoa se comporta como se não existisse.
*   **Soft Delete de Simulado:** A exclusão de `Simulado` também é um `soft delete` (`ativo` passa para `false`), preservando o histórico e a integridade com `Questões` vinculadas.

### ❓ Gerenciamento de Questões

*   **Numeração Automática:** `numero_questao` é atribuído automaticamente pelo sistema em sequência crescente dentro do simulado, a partir do número da 1ª questão do simulado (o ENEM Dia 2 começa na 91).
*   **Alternativa Correta:** `alternativa_correta` é um enum fechado (A, B, C, D, E), nunca texto livre.
*   **Componente Curricular:** Toda questão tem o seu `componente_curricular`. Ele pode ser escolhido na questão ou herdado pela divisão de área do simulado (RN-25): num ENEM, as questões de Matemática em sequência nascem com o componente certo.
*   **Conteúdo Opcional:** O campo `conteudo` é opcional para a descrição da questão.
*   **Posse de Questão:** Toda `Questão` precisa apontar para um `simulado_id` que exista e pertença ao usuário logado.
*   **Visibilidade Herdada:** A visibilidade de uma `Questão` é herdada do `Simulado` ao qual ela pertence; se o `Simulado` estiver inativo, suas `Questões` não são retornadas.

### 🔍 Busca e Filtro

*   **Simulados:** A listagem de simulados aceita busca por `identificacao` e, opcionalmente, filtro por período de `data_aplicacao`.
*   **Questões:** A listagem de `Questões` de um simulado aceita busca ou ordenação por `numero_questao`.

### ✅ Validação e Respostas

*   **Validação Dupla:** A validação ocorre tanto no formulário (frontend) quanto na API (backend) antes de gravar, sem confiar apenas na validação da tela.
*   **Respostas Claras:** Toda ação de criar, editar ou apagar retorna uma resposta clara (sucesso com o registro afetado ou erro com mensagem compreensível), nunca um `500 genérico`.
*   **Listagens Padrão:** Todas as listagens (GET) filtram por padrão apenas registros com `ativo = true`.

---

## 🛠️ Entidades e Atributos Chave

### 👤 Usuário

| Atributo    | Tipo    | Restrições                               |
| :---------- | :------ | :--------------------------------------- |
| `id`        | Serial  | Chave primária, NOT NULL                 |
| `nome`      | Varchar | NOT NULL                                 |
| `email`     | Varchar | NOT NULL, único                          |
| `senha_hash`| Varchar | NOT NULL                                 |
| `ativo`     | Boolean | NOT NULL, padrão `true`                  |

### 📝 Simulado

| Atributo          | Tipo    | Restrições                               |
| :---------------- | :------ | :--------------------------------------- |
| `id`              | Serial  | Chave primária, NOT NULL                 |
| `identificacao`   | Varchar | NOT NULL                                 |
| `data_aplicacao`  | Date    | NOT NULL                                 |
| `usuario_id`      | Integer | Chave estrangeira (`Usuário`), NOT NULL  |
| `ativo`           | Boolean | NOT NULL, padrão `true`                  |

### ❓ Questão

| Atributo               | Tipo                       | Restrições                               |
| :--------------------- | :------------------------- | :--------------------------------------- |
| `id`                   | Serial                     | Chave primária, NOT NULL                 |
| `numero_questao`       | Integer                    | NOT NULL, gerado automaticamente         |
| `alternativa_correta`  | Enum (A, B, C, D, E)       | NOT NULL, conjunto fechado               |
| `conteudo`             | Text                       | Opcional                                 |
| `componente_curricular'| Enum                       | NOT NULL, conjunto fechado               |
| `simulado_id`          | Integer                    | Chave estrangeira (`Simulado`), NOT NULL |

### 🏫 Turma

| Atributo     | Tipo    | Restrições                               |
| :----------- | :------ | :--------------------------------------- |
| `id`         | Serial  | Chave primária, NOT NULL                 |
| `nome`       | Varchar | NOT NULL                                 |
| `usuario_id` | Integer | Chave estrangeira (`Usuário`), NOT NULL  |
| `ativo`      | Boolean | NOT NULL, padrão `true`                  |

### 🧑‍🎓 Aluno

| Atributo   | Tipo    | Restrições                               |
| :--------- | :------ | :--------------------------------------- |
| `id`       | Serial  | Chave primária, NOT NULL                 |
| `nome`     | Varchar | NOT NULL                                 |
| `turma_id` | Integer | Chave estrangeira (`Turma`), NOT NULL    |
| `ativo`    | Boolean | NOT NULL, padrão `true`                  |

### ✍️ Resposta

O que um aluno marcou em uma questão.

| Atributo                | Tipo                 | Restrições                                              |
| :---------------------- | :------------------- | :------------------------------------------------------ |
| `id`                    | Serial               | Chave primária, NOT NULL                                |
| `aluno_id`              | Integer              | Chave estrangeira (`Aluno`), NOT NULL                   |
| `questao_id`            | Integer              | Chave estrangeira (`Questão`), NOT NULL                 |
| `alternativa_escolhida` | Enum (A, B, C, D, E) | NOT NULL; única por par (`aluno_id`, `questao_id`)      |

---

## 🔗 Relacionamentos

*   **Usuário 1 — N Simulado:** Cada usuário pode possuir muitos simulados; cada simulado pertence a um único usuário.
*   **Simulado 1 — N Questão:** Cada simulado pode possuir muitas questões; cada questão pertence a um único simulado.
*   **Usuário 1 — N Turma:** Cada usuário cadastra as próprias turmas.
*   **Turma 1 — N Aluno:** Todo aluno pertence a uma turma; a posse do aluno é a posse da turma.
*   **Aluno 1 — N Resposta N — 1 Questão:** A resposta liga um aluno a uma questão do simulado.

---

## 🎯 Turmas, Respostas e Correção

*   `/turmas` e `/turmas/{turma_id}/alunos`: CRUD com `soft delete`, sempre restrito ao usuário logado. Turma ou aluno de outra pessoa responde `404`, como se não existisse.
*   `PUT /simulados/{simulado_id}/alunos/{aluno_id}/respostas`: lança o gabarito do aluno em lote, e **substitui** o anterior. A questão que ficar de fora fica em branco. A mesma questão duas vezes, ou uma questão que o simulado não tem, responde `422` e não grava nada (tudo ou nada).
*   `GET /simulados/{simulado_id}/alunos/{aluno_id}/respostas`: o que o aluno marcou.
*   `GET /simulados/{simulado_id}/alunos/{aluno_id}/resultado`: a correção, calculada na hora: `total_questoes`, `total_acertos`, `nota` (de 0 a 10, com duas casas, questão em branco conta como erro) e `acertos_por_componente` (RN-20).

A conta da nota mora em `respostas/correcao.py`, uma função que recebe valores e devolve a resposta, sem banco nem HTTP. O `respostas/service.py` é a fachada: confere o dono do simulado e do aluno, busca o gabarito e as respostas e chama a função.

---

## 🏗️ Decisões de Arquitetura

*   **Organização Vertical:** Estrutura de pastas vertical por entidade (ex: `simulados/`, `questoes/`, `usuarios/`), contendo seus respectivos `models.py`, `schemas.py`, `erros.py`, `repository.py`, `service.py` e `controller.py`. Não existe uma pasta `controllers/` ou `services/` única para o projeto inteiro.
*   **Import Cruzado:** Imports entre pastas de entidade são permitidos e esperados, dado que `Questão` depende de `Simulado`.
*   **Tratamento de Erros:** O arquivo `erros.py` de cada entidade contém apenas as recusas específicas daquela entidade (ex: `SimuladoNaoEncontrado`). O tradutor de exceções (`@app.exception_handler`) é único, registrado no `main.py` para a classe-mãe de erro de cada entidade.

---

## ⚙️ Tecnologias Utilizadas (Stack)

Este projeto será desenvolvido utilizando as seguintes tecnologias:

*   **Backend:** Python com FastAPI
*   **Banco de Dados:** PostgreSQL
*   **ORM:** SQLAlchemy
*   **Containerização:** Docker
*   **Controle de Versão:** Git e GitHub
*   **Gerenciamento de Dependências:** Poetry
*   **Testes (backend):** pytest

---

## 📓 Diário de Decisões (Programação III)

Este projeto será acompanhado por um "Diário de Decisões", um registro das escolhas arquiteturais e de design tomadas ao longo do desenvolvimento. Ele documentará o problema enfrentado, as alternativas consideradas, a decisão final e suas consequências, servindo como base para a defesa da arquitetura no final da disciplina.


🖊️ *Diário de decisões — Encontro 5 (Repository)*
Como já estava usando SQLAlchemy, verifiquei que parte do padrão Repository já vem embutido com a Session, então pensei em não criar essa camada separada. Mas decidi manter mesmo assim, porque duas das minhas regras de negócio não são só "buscar e salvar": a RN09 diz que excluir um simulado é soft delete (só marca ativo = False, nunca apaga de verdade) e a RN18 diz que toda listagem deve mostrar só os ativos por padrão. Se eu deixasse isso solto no service.py, a regra de negócio ficaria misturada com o jeito de mexer no banco (o .filter() e o .commit() do SQLAlchemy). Por isso criei o repository.py com métodos de nome de negócio (listar, buscar, criar, atualizar, desativar), que escondem esse "como" e devolvem sempre objetos Simulado, nunca tuplas ou dicionários crus.
Para confirmar que a separação funcionou, abri o service.py e procurei por Session e .query. Não achei nenhum: ele só recebe o db e repassa para o repositório, sem saber o que fazer com ele. A diferença para o exemplo da aula é que não tenho um dependencias.py separado; quem escolhe e entrega a conexão é o próprio Depends(get_db) do FastAPI. No meu caso concluo que o Repository valeu a pena, não por causa de uma futura troca de banco, mas porque ele já esconde o soft delete e o filtro padrão. Caso meu projeto tivessse apenas um CRUD simples, sem essas duas regras, talvez eu teria decidido não criar essa camada.


🖊️ *Diário de decisões — Encontro 7 (Strategy)*
**Antes:** Não hávia escada de If's
A regra de agrupar por intervalo e por disciplina utilizada para contar acertos por disciplina nasceu já como Strategy porque a mistura de blocos de questões com faixas contínuas (Ex: Matemática de 1 a 10, Fisica 11 a 20) e blocos com disciplinas embaralhadas dentro de uma faixa (Ciências Humanas (questões 1 a 45): Questão 1: Geografia, Questão 2: Sociologia, ..., Questão 9: Geografia) foi definida a partir do conhecimento do método Strategy.

"O que ficou mais fácil foi acrescentar um terceiro jeito de dividir área (DivisaoUnica, para simulados de uma área só) sem tocar em nada além do divisao_area.py (demonstrando no git diff --stat). Isso deixou claro o valor prático do padrão: o service.py nunca precisa saber quantos tipos de divisão existem, só que existe UM tipo que responde à pergunta certa.

O que ficou mais complicado foi a construção dos objetos. No exemplo da biblioteca, o dicionário guarda as políticas já prontas, porque nenhuma delas precisa de dado nenhum para nascer. No meu caso, DivisaoPorFaixa e DivisaoPorListaExplicita dependem dos dados daquele simulado específico (as faixas, ou o mapa), então o dicionário teve que guardar as classes, não os objetos, e uma função (divisao_para) monta o objeto certo na hora, com os dados certos. O que aproximou do padrão Factory Method, mas decisão de QUAL classe usar continua sendo Strategy, porém a MONTAGEM do objeto já não é tão simples quanto no exemplo da aula que usava dicionário."

🖊️ *Diário de decisões — Encontro 8 (Factory Method)*

Como no padrão Strategy teve uma aproximação com o Factory Method, é possível fazer a transformação completa  tirando do divisao_para a responsabilidade de escolher e montar diretamente as estratégias e criar uma fábrica específica para isso. Essa fábrica receberia os dados do simulado (o tipo de divisão, as faixas ou o mapa) e teria um método que construiria a estratégia correspondente, devolvendo um objeto pronto para uso. Assim, o código que usa a divisão não precisaria conhecer as classes concretas nem saber quais dados cada uma exige: apenas pediria à fábrica a estratégia adequada. Dessa forma, O Strategy continuaria definindo as diferentes formas de dividir a área, enquanto o Factory Method centralizaria a criação dos objetos e poderia ser estendido para novos tipos de divisão sem espalhar essa lógica pelo sistema.

**Revisto no fechamento do projeto (Strategy):**

**Antes:** o Strategy existia, mas estava solto: `area_da_questao`, no service dos simulados, não era chamada por ninguém além dos testes, e as áreas eram texto livre ("Matemática"), diferente do componente das questões.

**Depois:** o simulado guarda a sua divisão de área (`tipo_divisao` e `dados_divisao`), e a questão nova que chega sem componente o herda pela divisão (RN-25). O `questoes/service.criar` pergunta ao `simulados/service.componente_da_questao`, que pergunta à divisão — e nenhum dos dois sabe se ela é por faixa, por lista ou única. As áreas viraram o enum `Disciplina`, o mesmo das questões.

**Por que valeu:** num ENEM, as 45 questões de Matemática nascem com o componente certo, sem escolher 45 vezes. Decidi que a faixa pode ser parcial: o bloco embaralhado de Ciências da Natureza (Química, Física e Biologia misturadas) fica fora das faixas, e o componente dessas questões é escolhido na própria questão — ali não há regra a seguir. Se um dia esse bloco também precisar ir para o simulado, entra um tipo novo de divisão sem abrir o service, que é para isso que o padrão serve.

**A prova:** os testes antigos do Strategy (`test_back.py`, os de `area_da_questao`) passaram sem mudar nenhuma linha; os novos provam a herança e o limite da faixa (a última questão herda, a seguinte é recusada). Trocando o `<=` por `<` no fim da faixa, 7 testes ficam vermelhos.

**Revisto no fechamento do projeto (Factory Method):**

**Antes:** o `divisao_para` escolhia a classe e também montava o objeto, com dados escritos à mão em Python (listas de tuplas, dicionários com chave número).

**Depois:** a divisão vem do banco em JSON, e cada classe ganhou o seu `@classmethod criar(cls, dados)`, que lê só o seu formato. O `divisao_para` só escolhe: `DIVISOES[tipo].criar(dados)`. Um formato errado (chave faltando, componente que não existe, faixa que termina antes de começar) vira uma recusa clara (422), e não um erro 500.

**Por que valeu:** cada divisão precisa de dados diferentes para nascer, e cada uma tem uma conversão própria — a lista explícita precisa transformar a chave `"3"` do JSON no número 3, e só ela sabe disso. Tirando o `int(...)` dessa conversão, o teste dela fica vermelho.

🖊️ *Diário de decisões — Encontro 9 (Facade)*

O padrão de projeto vai ser atualizado assim que a parte de resposta do aluno for implementada em que a operação corrigir(aluno_id, simulado_id) encapsula toda a complexidade de buscar dados em múltiplas tabelas e fazer comparações, expondo uma interface simples ao Controller.
A lógica do padrão Facade será:
1. Receber aluno_id e simulado_id.
2. Buscar o Simulado e valida que ele existe e está ativo = true.
3. Buscar todas as Questões do Simulado.
4. Buscar todas as Respostas do aluno para aquelas Questões.
5. Comparar Questao.alternativa_correta com Resposta.alternativa_escolhida para cada questão.
6. Calcular total_acertos, total_questoes e nota (conforme fórmula a ser definida).
7. Criar um registro em Resultado com esses valores agregados.
8. Retornar o resultado ao cliente.

**Revisto no fechamento do projeto:**

**Antes:** a correção foi implementada como duas funções, `lancar` e `corrigir`, no `respostas/service.py`. Elas faziam a sequência, mas também tinham a regra do gabarito (o `_conferir_itens`, que recusa questão repetida ou que o simulado não tem) e chamavam o `repository` direto. Pelo Encontro 9, isso é um service que coordena, e não uma fachada: a fachada não decide nada e só chama services.

**Depois:** a sequência foi para uma classe, a `CorrecaoFacade` (`respostas/fachada.py`), que recebe as quatro peças no `__init__` (questões, alunos, respostas e a conta) e tem um método para cada operação: `listar`, `lancar` e `corrigir`. O `respostas/service.py` ficou só com o assunto dele: conferir e gravar o gabarito (RN-23) e listar o que o aluno marcou. O controller recebe a fachada pelo `Depends(obter_correcao)`.

**Por que valeu:** são quatro peças numa ordem que importa (primeiro o simulado, depois o aluno; se a ordem mudar, a recusa que aparece muda), e a rota não conhece nenhuma delas. A regra mudou de lugar sem mudar de comportamento: os testes de `test_respostas.py` só trocaram `service.` por `fachada.` na linha que chama, nenhum `assert` mudou, e os 105 testes continuam passando. Ficou diferente do plano acima em um ponto: o resultado não é gravado numa tabela, é calculado na hora (RN-24).

**O segundo cliente:** no começo, a fachada tinha um cliente só, a rota do resultado. Depois veio a correção por turma: a tela mostra a turma inteira, com a nota de cada aluno (o boletim, em `respostas/boletim.py`). O boletim não refaz a conta: para cada aluno, ele pede `fachada.corrigir(...)`, a mesma chamada da rota do resultado. São dois clientes de verdade, como a rota e o totem da aula. Se a sequência da correção mudar, os dois acompanham sem mudar uma linha deles, e a nota do boletim e a do resultado nunca discordam, porque a conta mora num lugar só.

🖊️ *Diário de decisões — Encontro 10 (Revisão e refatoração)*

Revendo as decisões dos encontros anteriores, a que eu tomaria diferente é a do Strategy da divisão de área (Encontro 7).

No Encontro 7, o Strategy decidia a área de uma questão a partir da faixa de questões (ou de um mapa de questão para área) que o simulado teria. Mas o sistema final não guarda isso em lugar nenhum: cada questão já traz o seu componente curricular (o campo `componente_curricular`), exigido pela RN-10. Por isso a correção pega o componente direto desse campo, e nenhum fluxo do sistema chama o Strategy (só os testes).

O que eu faria hoje: ligar o Strategy ao simulado. O simulado passaria a guardar o tipo e os dados da divisão (as faixas ou o mapa), e a questão herdaria o componente a partir dele. Assim, num simulado de 90 questões, ninguém precisaria digitar o componente 90 vezes, e o padrão teria um uso real no sistema.

🖊️ *Diário de decisões — Encontro 12 (testes unitários)*

**O que estava difícil de testar**

No teste do cadastrar usuário foi preciso criar o dicionário de dados dentro de uma função e não como variável. Isso foi preciso porque a chave `senha` é removida do dicionário recebido, e o hash vai para um dicionário novo. Percebi que uma função que muda os argumentos que recebe é difícil de testar e de usar, porque, se o dicionário for usado uma segunda vez, o dado virá sem a senha.

Para testar o `gerar_hash`, que só recebe uma senha e devolve um hash, precisei criar um `conftest.py` definindo a `SECRET_KEY`. Isso foi necessário porque o `seguranca.py` exige a `SECRET_KEY` quando é importado. Percebi que o módulo estava acoplado a uma configuração que a função de hash não usa.

**O que foi fácil de testar**

Foi fácil testar os `services` porque eles são as regras de negócio: não levantam erro de protocolo (o controller faz isso), não montam consulta (o repository faz isso) e não abrem conexão (o `get_db` faz isso). Assim, só precisei chamar as funções direto, usando um banco em memória.

**O que os limites ensinaram**

Se eu tivesse testado só os casos normais, como uma questão no meio de uma faixa de questões, uma mudança no começo da faixa passaria despercebida. O teste da questão 0 foi o único que pegou o erro, porque ela está fora da faixa, logo antes do começo.

Os atritos encontrados nos testes revelaram que talvez seja interessante ler a `SECRET_KEY` dentro das funções que a usam, e não no topo do arquivo.

---

## 🧹 Refatoração (Encontro 10)

Três cheiros achados com as seis perguntas do encontro e arrumados em um commit `refactor:` cada, sem mudar o que o sistema faz.

| Cheiro | Onde | Antes | Depois | O que doía |
| :----- | :--- | :---- | :----- | :--------- |
| duplicado | `backend/app/main.py`, linhas 42-67 | cinco funções `traduzir_recusa_de_…`, cada uma com `codigo = 404 if isinstance(erro, TurmaNaoEncontrada) else 409` | uma tabela `RECUSAS = {ErroDeTurma: (TurmaNaoEncontrada, 404), …}` e uma função `tradutor_de_recusa` que monta cada tradutor | cada entidade nova copiava uma função inteira; agora custa uma linha |
| número mágico | `backend/app/turma/schema.py` (linhas 7, 8, 13 e 31) e `backend/app/alunos/schemas.py` (linhas 7 e 26) | `if len(nome) < 2:` com "pelo menos 2 caracteres" na mensagem, e `max_length=120` escrito em quatro lugares | `NOME_MINIMO = 2` e `NOME_MAXIMO = 120`, usados na condição, na mensagem e nos quatro campos | o 2 estava escrito duas vezes, e nada dizia que o 120 é o tamanho da coluna do banco |
| função longa (e mais de um motivo para mudar) | `backend/app/respostas/service.py`, `lancar` (linhas 38-62, 25 linhas) | a mesma função preparava, validava o gabarito (questão repetida, ou que o simulado não tem) e gravava | `_conferir_itens` só valida, e o `lancar` conta a história em 16 linhas: prepara, confere, grava, devolve | para mudar a regra do gabarito era preciso ler a gravação junto |

**Rede de segurança:** os testes de `backend/test/`, que estavam verdes antes e depois de cada passo (102 testes). Os dois pontos que ainda não tinham teste ganharam um commit `test:` de caracterização antes de qualquer mudança (`test_tradutores_de_erro.py` e `test_nomes.py`, 30 testes que registram o comportamento de hoje). Durante as refatorações nenhum teste foi alterado: o `git diff --name-status` desde a `main` mostra só esses dois arquivos de teste, como novos. Para provar que a rede pega erro, troquei o 404 da turma por 400 (falhou 1 teste) e o mínimo do nome de 2 para 3 (falharam 2), e desfiz com `git restore`.

**Cheiros que vi e deixei de fora:** o mesmo mínimo de 2 caracteres em `usuarios/schemas.py` (a regra do nome da pessoa, que é outra) e os nomes `q`, `r` e `i` nas listas de `respostas/service.py` (o cheiro mais leve dos que achei).

---

## 🚀 Como Rodar o Projeto

O projeto tem duas partes, e cada uma roda num terminal: a **API** (pasta `gab_grading/backend`) e o **app Flutter** (pasta `gab_grading/frontend`). Suba a API primeiro.

### O que instalar antes

*   **Git**, para clonar o repositório.
*   **Python 3.13** (o `pyproject.toml` exige `>=3.13`).
*   **Poetry**, que instala as dependências da API.
*   **Flutter SDK** (com o Dart), e o **Google Chrome** para abrir o app.

```bash
git clone https://github.com/devagnerlp/projetosflutter.git
cd projetosflutter/gab_grading
```

### A API (terminal 1)

1.  **Instalar as dependências:**
    Entre na pasta da API, onde está o `pyproject.toml`, e execute:
    ```bash
    cd backend
    poetry install
    ```
    Se o Poetry não achar o Python 3.13 sozinho, indique-o com `poetry env use 3.13` (ou o caminho do executável) e rode o `poetry install` de novo.

2.  **Configurar as variáveis de ambiente:**
    Crie um arquivo chamado `.env` dentro de `gab_grading/backend` (ao lado do `pyproject.toml`). Este arquivo **não** deve ser enviado para o Git, pois contém informações sensíveis. Preencha-o com as seguintes variáveis, adaptando os valores conforme necessário:
    ```
    DATABASE_URL=sqlite:///./gabgrading.db
    SECRET_KEY=sua_chave_secreta_aqui
    ```
    *   Para `DATABASE_URL`, você pode usar o valor padrão para SQLite ou configurar para PostgreSQL se preferir.
    *   Para `SECRET_KEY`, gere uma chave aleatória e forte.

3.  **Aplicar as migrações do banco de dados:**
    O Alembic gerencia o esquema do banco. Execute o comando para criar as tabelas `usuarios`, `simulados`, `questoes`, `turmas`, `alunos` e `respostas` (funciona também num banco vazio):
    ```bash
    poetry run alembic upgrade head
    ```
    Este comando criará o arquivo do banco de dados (se for SQLite) e todas as tabelas necessárias.

4.  **Iniciar o servidor da API:**
    ```bash
    poetry run uvicorn app.main:app --reload
    ```
    A API estará disponível em `http://127.0.0.1:8000`.

5.  **Acessar a documentação interativa:**
    Abra seu navegador e vá para `http://127.0.0.1:8000/docs` para explorar os endpoints da API e realizar testes.

### O app Flutter (terminal 2)

Com a API rodando, abra outro terminal na pasta `gab_grading` e execute:

1.  **Baixar os pacotes do app:**
    ```bash
    cd frontend
    flutter pub get
    ```

2.  **Abrir o app no Chrome, apontando para a API:**
    ```bash
    flutter run -d chrome --dart-define=API_URL=http://127.0.0.1:8000
    ```
    O `--dart-define=API_URL=...` diz ao app onde está a API (o valor é lido em `lib/repositories/usuario_repository.dart`). Sem ele, o app já usa `http://127.0.0.1:8000`; troque o endereço se a API estiver em outro lugar, como na nuvem (veja "Como Colocar no Ar").

3.  **Entrar:** na tela de login, toque em **Criar uma conta**, cadastre um usuário e entre. Daí em diante, siga o fluxo descrito em "O fluxo completo pelo app".

---

## 🧪 Como Rodar os Testes

Os testes do backend usam o `pytest` e ficam em `backend/test/`. O `poetry install` já instala o `pytest` (grupo de desenvolvimento). Dentro da pasta `backend/`, execute:

```bash
poetry run pytest -v
```

Não é preciso criar o `.env` nem subir a API: o `test/conftest.py` define uma `SECRET_KEY` de teste e cada teste recebe um banco SQLite em memória, novo e vazio, sem encostar no `gabgrading.db`.

| Arquivo | O que testa |
| :------ | :---------- |
| `test_endpoints.py` | **A API inteira, pela porta da frente** (o `TestClient`): sem token e senha errada (401), criar (201), o Bruno não vê o simulado da Ana, editar (200), excluir (204), 404, a recusa (422), a busca, a divisão inválida, a herança do componente e a correção |
| `test_back.py` | A divisão de área (Strategy) e o `criar` de cada divisão a partir do JSON (Factory Method), com os limites de cada lado e a recusa (`pytest.raises`) |
| `test_seguranca.py` | O hash da senha (RN-02) e o token JWT, incluindo o token com assinatura inválida |
| `test_usuario.py` | Cadastro, e-mail repetido (RN-01), login e conta inativa (RN-06) |
| `test_simulados.py` | Posse por dono (RN-08), soft delete (RN-09), visibilidade (RN-18), a busca e o período (RN-14), a divisão de área conferida ao salvar (RN-25) e o número da 1ª questão (RN-12) |
| `test_questoes.py` | Numeração automática a partir da 1ª questão do simulado (RN-12), posse (RN-11), visibilidade herdada (RN-13) e a herança do componente pela divisão (RN-25) |
| `test_correcao.py` | A conta da nota: acertos, nota de 0 a 10, questão em branco e acertos por componente (RN-20) |
| `test_turmas_alunos.py` | Posse de turmas e alunos, soft delete e o aluno que some com a turma |
| `test_respostas.py` | Lançar o gabarito em lote (substitui, tudo ou nada, recusas) e a correção ponta a ponta |
| `test_tradutores_de_erro.py` | O código HTTP de cada recusa (404, 409, 422 e o 401 com o cabeçalho) |
| `test_nomes.py` | As regras do nome de turma e de aluno: mínimo, máximo e espaços |
| `test_cors.py` | O CORS aceita o endereço do app na nuvem (`ENDERECO_DO_APP`) e o `localhost` |

Para rodar um arquivo só: `poetry run pytest test/test_back.py -v`.

Os testes de endpoint usam o `TestClient` do FastAPI, que nesta versão precisa do pacote `httpx2`. Ele está no grupo de desenvolvimento do Poetry: o `poetry install` já o instala, e a imagem Docker da API não o leva.

Os testes do app usam o `flutter test` e ficam em `frontend/test/`: as telas de verdade, com uma API de mentira, sem abrir o navegador. Dentro da pasta `frontend/`, execute:

```bash
flutter test
```

---

## ☁️ Como Colocar no Ar (Docker e Render)

O sistema no Render são três peças, e a ordem importa: **o banco, a API, o app**, e a volta, em que a API libera o app no CORS.

Atenção ao *Root Directory*: este repositório tem a pasta `gab_grading/` dentro dele (ao lado de outros projetos), então os caminhos começam por ela.

| Peça | No Render | Como é feita |
| :--- | :-------- | :----------- |
| **Banco** | PostgreSQL, plano Free | só criar e copiar o endereço (aba *Internal*) |
| **API** | Web Service, *Language* **Docker**, *Root Directory* `gab_grading/backend` | o `Dockerfile`: instala as dependências do `poetry.lock` (sem as de desenvolvimento), copia o código e, ao ligar, roda `alembic upgrade head` e sobe o uvicorn na porta que o Render dá (`PORT`) |
| **App** | Static Site, *Root Directory* `gab_grading/frontend`, *Publish Directory* `build/web` | o *Build Command* clona o Flutter e roda `flutter build web --dart-define=API_URL=$API_URL` |

*Build Command* do app, para colar no Render:

```bash
git clone https://github.com/flutter/flutter.git -b stable --depth 1 sdk && sdk/bin/flutter build web --dart-define=API_URL=$API_URL
```

**Variáveis** (na tela de cada serviço; elas fazem o papel do `.env`, que **nunca** vai para o Git):

| Onde | Variável | Valor |
| :--- | :------- | :---- |
| API | `DATABASE_URL` | o endereço do banco, trocando o começo `postgresql://` por `postgresql+psycopg://` (o driver do projeto é o psycopg 3) |
| API | `SECRET_KEY` | gerada pelo próprio Render (*Generate*): não é a do seu `.env` |
| API | `ENDERECO_DO_APP` | o endereço público do app, **sem a barra no fim**; é o que libera o CORS |
| App | `API_URL` | o endereço público da API, sem a barra no fim; entra no app na hora de construir (`--dart-define`) |

**O que o projeto tem para isso:**
- `backend/Dockerfile` usa `python:3.13-slim`, a versão que o `pyproject.toml` exige (`>=3.13`), e `poetry install --only main --no-root`.
- `backend/poetry.lock` está no Git (antes a regra `*.lock` o ignorava), para a imagem instalar as mesmas versões que foram testadas.
- `backend/.dockerignore` deixa de fora o `.env`, os bancos locais (`*.db`) e os testes.
- O driver `psycopg[binary]` entrou nas dependências, e as migrações do Alembic foram ajustadas para o PostgreSQL: o tipo `alternativacorreta` é criado uma vez só (antes, a migração das respostas o criaria de novo e daria *type already exists*), e o modo offline (`alembic upgrade head --sql`) passou a funcionar.
- No `main.py`, o CORS aceita o endereço de `ENDERECO_DO_APP` além do `localhost`.
- No app, `enderecoDaApi` vem de `--dart-define=API_URL=...`; sem ele, continua sendo `http://127.0.0.1:8000`, e o desenvolvimento local não muda.

**Cuidados com o sistema público:**
- **A chave:** a `SECRET_KEY` da nuvem é outra e não está no Git.
- **O `/docs` fica público:** qualquer pessoa vê as rotas, e por isso cada rota exige o token (RN-04) e só devolve os dados do dono (RN-08).
- **Plano gratuito:** a API dorme depois de 15 minutos sem uso (o primeiro acesso leva cerca de 1 minuto), e o banco expira 30 dias depois de criado e não tem backup.

---

## 🤝 Contribuição e Histórico


O cadastro chama `POST /usuarios/` pelas mesmas camadas do login e já entra com a conta nova. Quando a API recusa (e-mail repetido, campo inválido), a frase aparece na tela.
O token fica no aparelho (`shared_preferences`, que no navegador é o `localStorage`), num repositório próprio, o `TokenRepository`. O `main` o restaura antes de abrir o app: se a API ainda o aceita, o F5 não derruba a sessão. O Sair apaga o token.

A tela de simulados chama `GET /simulados/` pelas camadas do app (tela, `SimuladoService`, `SimuladoRepository`), com o token no cabeçalho, e mostra só os simulados de quem está logado. Ela tem quatro estados: carregando, erro (com Tentar de novo), lista vazia e a lista.
Tocar num simulado abre o detalhe pela rota `/simulado`, com o id nos `arguments`: o detalhe busca o simulado na API (`GET /simulados/{id}`), para mostrar o dado de agora. Sem o id (um F5 no detalhe apaga os `arguments`), a tela mostra a lista.
Para isso o backend passou a filtrar por dono (RN-08): a listagem devolve só os simulados do usuário do token, e ver, editar ou apagar o de outra pessoa responde 404.

O app cria, edita e exclui simulados pelas camadas (tela, `SimuladoService`, `SimuladoRepository`), com o token no cabeçalho: `POST /simulados/`, `PATCH /simulados/{id}` e `DELETE /simulados/{id}`. Um formulário só (`FormularioScreen`) serve para criar e para editar, e a data pode ser digitada (dd/mm/aaaa) ou escolhida no calendário. O dono do simulado não vai no corpo: a API o tira do token (RN-05), e por isso o `SimuladoCriar` deixou de pedir o `usuario_id`.
A validação acontece nas duas pontas: o `validator` de cada campo antes de enviar (identificação preenchida e data que existe, como 09/11/2025, e não 31/02), e a API, que recusa com 422; a frase da API aparece na tela. Excluir pede confirmação num diálogo. Depois de cada operação, a tela fecha com `true`, e a lista pede os simulados de novo.

### 🧭 O fluxo completo pelo app

1.  **Simulados** (menu): o campo no alto busca pela identificação, o `+` cria, e o detalhe edita e exclui. No formulário, o número da 1ª questão (como no caderno de prova) e a divisão de área (sem divisão, por faixas ou área única).
2.  **Questões e gabarito** (no detalhe do simulado): lista as questões com a alternativa certa de cada uma. O `+` cadastra uma questão (componente curricular e alternativa certa em listas fechadas, conteúdo opcional), e o toque edita. Na questão nova, o componente pode ser **Herdar da divisão do simulado**: a API o descobre pela divisão (RN-25). O número da questão é atribuído pela API, e a questão não se exclui (RN-13).
3.  **Turmas** (menu): o `+` cadastra, e o detalhe da turma edita, exclui e mostra os alunos, onde se adiciona, edita e exclui cada aluno.
4.  **Corrigir alunos** (no detalhe do simulado): em cima, as turmas já corrigidas neste simulado (quantos de quantos alunos); no meio, a caixa suspensa **Corrigir uma turma**; embaixo, os alunos da turma escolhida, cada um com a nota ou *Sem respostas* (o boletim). O toque no aluno abre as respostas dele. A tela de respostas mostra uma linha por questão com as letras A a E; tocar na letra marca, e tocar de novo desmarca (a questão em branco conta como erro). **Salvar e corrigir** envia o gabarito do aluno de uma vez (`PUT`, que substitui o anterior) e abre o resultado.
5.  **Resultado:** a nota (de 0 a 10), os acertos e os acertos por componente curricular (RN-20). Quem calcula é a API, e o app só mostra.

### ✅ Checklist das seis funcionalidades mínimas

- [x] **Autenticação:** login e cadastro pelo app e pela API, a senha guardada em hash (bcrypt) e o token JWT no cabeçalho de todo pedido. *Como provar:* sair pelo menu, tentar abrir a lista e cair no login; entrar de novo.
- [x] **CRUD:** o `+` da lista cria o simulado, e o detalhe edita e exclui (com a pergunta de confirmação). *Como provar:* criar, editar e excluir um simulado.
- [x] **Relacionamento com o usuário:** cada um vê só os seus simulados, turmas e alunos; o dono vem do token, nunca do corpo do pedido (RN-05). *Como provar:* entrar com outra conta, e a lista é outra (o teste `test_o_bruno_nao_ve_o_simulado_da_ana` prova o mesmo pela API).
- [x] **Validação nas duas pontas:** o formulário barra o campo vazio, a data que não existe e a faixa que termina antes de começar; a API recusa de novo (422 e 409), e a frase dela aparece na tela. *Como provar:* salvar com a identificação vazia (o app barra) e com só 2 letras (a API recusa).
- [x] **Busca/filtro:** o campo **Buscar pela identificação** no alto da lista de simulados; quem filtra é a API (`GET /simulados/?identificacao=...`, RN-14), e a lista vazia diz o que foi procurado. *Como provar:* uma busca que acha e uma que não acha.
- [x] **Feedback visual:** toda ação que muda dados mostra uma faixa (o `SnackBar`): verde quando deu certo (*Simulado salvo*, *Simulado excluído*) e vermelha quando a API recusou (*Não deu para salvar*). *Como provar:* salvar, provocar uma recusa e excluir.

As telas novas seguem o padrão do CRUD de simulados (tela, service, repository, token da sessão e a frase da API na tela). Como elas repetem o mesmo pedido à API, os repositórios usam um cliente comum (`ApiCliente`), e os services, a função `traduzir`, que transforma a recusa da API na frase que a tela mostra. O bloco dos quatro estados (carregando, erro, vazia e a lista) virou o widget `EstadosDaTela`, usado pelas telas novas.

---

## 🖼️ Protótipo Frontend

Uma pasta `prototipo/` conterá os prints das telas essenciais do frontend, servindo como referência visual para o desenvolvimento do backend.


</div>