import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../routes.dart';
import '../services/sessao_service.dart';
import '../tema.dart';
import '../widgets/logotipo.dart';

// A camada de apresentação: recebe o clique, pede ao service e mostra a resposta.
class LoginScreen extends StatefulWidget {
  const LoginScreen({super.key});

  @override
  State<LoginScreen> createState() => _LoginScreenState();
}

// O State guarda o que muda na tela (o que foi digitado, se está carregando,
// a frase de erro). Cada setState redesenha a tela com os valores novos.
class _LoginScreenState extends State<LoginScreen> {
  // Os controllers guardam o texto de cada campo; a tela lê com .text.
  final email = TextEditingController();
  final senha = TextEditingController();
  bool carregando = false;
  String? erro;
  // O olho do campo da senha: false esconde (os pontinhos), true mostra.
  bool senhaVisivel = false;

  Future<void> entrar() async {
    setState(() {
      carregando = true;
      erro = null;
    });
    try {
      // context.read pega a sessão que está no topo do app (o Provider do
      // main.dart) sem ficar observando: é para chamar, e não para mostrar.
      await context.read<SessaoService>().entrar(email.text, senha.text);
    } on ErroDeLogin catch (e) {
      setState(() {
        carregando = false;
        erro = e.mensagem;
      });
      return;
    }
    // A tela pode ter fechado durante o await: sem ela, não há o que navegar.
    if (!mounted) return;
    // pushReplacementNamed troca o login pelo início: o voltar não leva ao login.
    Navigator.pushReplacementNamed(context, AppRoutes.inicio);
  }

  // Quando a tela sai de vez, os controllers são descartados (liberam memória).
  @override
  void dispose() {
    email.dispose();
    senha.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    // Sem barra de cima: como no protótipo, o logotipo abre a tela.
    return Scaffold(
      body: Center(
        child: SingleChildScrollView(
          child: Container(
            constraints: const BoxConstraints(maxWidth: 420),
            padding: const EdgeInsets.all(24),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.stretch,
              children: [
                const Align(alignment: Alignment.centerLeft, child: Logotipo(tamanho: 52)),
                const SizedBox(height: 12),
                const Text(
                  'Gerencie simulados e gabaritos com simplicidade.',
                  style: TextStyle(fontSize: 16, color: Colors.black54),
                ),
                const SizedBox(height: 24),
                // O cartão com os campos e os botões.
                Card(
                  color: Cores.cartao,
                  child: Padding(
                    padding: const EdgeInsets.all(20),
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.stretch,
                      children: [
                        TextField(
                          controller: email,
                          decoration: const InputDecoration(
                            labelText: 'E-mail',
                            prefixIcon: Icon(Icons.mail_outline),
                          ),
                          keyboardType: TextInputType.emailAddress,
                        ),
                        const SizedBox(height: 16),
                        TextField(
                          controller: senha,
                          decoration: InputDecoration(
                            labelText: 'Senha',
                            prefixIcon: const Icon(Icons.lock_outline),
                            // O olho troca o senhaVisivel; o setState redesenha o
                            // campo, que passa a mostrar (ou esconder) a senha.
                            suffixIcon: IconButton(
                              tooltip: senhaVisivel ? 'Esconder a senha' : 'Mostrar a senha',
                              icon: Icon(senhaVisivel ? Icons.visibility_off : Icons.visibility),
                              onPressed: () => setState(() => senhaVisivel = !senhaVisivel),
                            ),
                          ),
                          obscureText: !senhaVisivel,
                          // O Enter na senha já entra.
                          onSubmitted: (_) => carregando ? null : entrar(),
                        ),
                        if (erro != null) ...[
                          const SizedBox(height: 16),
                          Text(
                            erro!,
                            textAlign: TextAlign.center,
                            style: const TextStyle(color: Colors.red),
                          ),
                        ],
                        const SizedBox(height: 20),
                        ElevatedButton.icon(
                          onPressed: carregando ? null : entrar,
                          icon: const Icon(Icons.login),
                          label: Text(carregando ? 'Entrando...' : 'Entrar'),
                        ),
                        const SizedBox(height: 8),
                        Row(
                          children: [
                            Expanded(
                              child: TextButton(
                                // Ainda não faz nada: recuperar a senha (por e-mail)
                                // ficou fora do escopo do projeto. É o link do protótipo.
                                onPressed: () {},
                                child: const Text('Esqueci a senha'),
                              ),
                            ),
                            Expanded(
                              child: TextButton(
                                onPressed: () {
                                  Navigator.pushNamed(context, AppRoutes.cadastro);
                                },
                                child: const Text('Criar uma conta'),
                              ),
                            ),
                          ],
                        ),
                      ],
                    ),
                  ),
                ),
              ],
            ),
          ),
        ),
      ),
    );
  }
}
