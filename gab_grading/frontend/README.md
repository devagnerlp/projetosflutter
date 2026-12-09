# GabGrading — app Flutter

O app do GabGrading: o professor entra, cadastra simulados, questões, turmas e alunos, lança as respostas
de cada aluno e vê a correção. Ele conversa com a API da pasta `../backend`.

A documentação completa do projeto (regras, arquitetura, testes e deploy) está no
[README do GabGrading](../readme.md).

## Como rodar

Precisa do **Flutter SDK** e do **Google Chrome**, e da API já rodando (veja "Como Rodar o Projeto" no
README do GabGrading). Dentro desta pasta (`gab_grading/frontend`):

```bash
flutter pub get
flutter run -d chrome --dart-define=API_URL=http://127.0.0.1:8000
```

O `--dart-define=API_URL=...` diz onde está a API. Sem ele, o app usa `http://127.0.0.1:8000`.

## Como testar

```bash
flutter test
```

Os testes ficam em `test/` e abrem as telas de verdade com uma API de mentira, sem navegador.

## Onde está cada coisa

| Pasta | O que guarda |
| :--- | :--- |
| `lib/telas/` | as telas |
| `lib/widgets/` | peças de tela usadas em vários lugares |
| `lib/services/` | as regras do app, a sessão e a tradução das recusas da API |
| `lib/repositories/` | o único lugar que fala HTTP com a API |
| `lib/models/` | os dados (simulado, questão, turma, aluno, resultado) |
