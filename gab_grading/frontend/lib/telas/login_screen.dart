import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../routes.dart';
import '../services/sessao_service.dart';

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
    return Scaffold(
      appBar: AppBar(title: const Text('GabGrading')),
      body: Center(
        child: SingleChildScrollView(
          child: Container(
            constraints: const BoxConstraints(maxWidth: 400),
            padding: const EdgeInsets.all(24),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.stretch,
              children: [
                const Icon(Icons.local_library, size: 72),
                const SizedBox(height: 8),
                const Text(
                  'Entrar',
                  textAlign: TextAlign.center,
                  style: TextStyle(fontSize: 24, fontWeight: FontWeight.bold),
                ),
                const SizedBox(height: 24),
                TextField(
                  controller: email,
                  decoration: const InputDecoration(
                    labelText: 'E-mail',
                    border: OutlineInputBorder(),
                  ),
                  keyboardType: TextInputType.emailAddress,
                ),
                const SizedBox(height: 16),
                TextField(
                  controller: senha,
                  decoration: const InputDecoration(
                    labelText: 'Senha',
                    border: OutlineInputBorder(),
                  ),
                  obscureText: true,
                ),
                if (erro != null) ...[
                  const SizedBox(height: 16),
                  Text(
                    erro!,
                    textAlign: TextAlign.center,
                    style: const TextStyle(color: Colors.red),
                  ),
                ],
                const SizedBox(height: 24),
                ElevatedButton(
                  onPressed: carregando ? null : entrar,
                  child: Text(carregando ? 'Entrando...' : 'Entrar'),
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
      ),
    );
  }
}
