import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../routes.dart';
import '../services/sessao_service.dart';
import '../widgets/app_drawer.dart';

// A tela inicial: quem está logado vem da sessão, e não de um construtor.
class InicioScreen extends StatelessWidget {
  const InicioScreen({super.key});

  @override
  Widget build(BuildContext context) {
    // context.watch (dentro do build) observa a sessão: se ela mudar, a tela
    // se redesenha. O ! diz que o usuário não é null aqui: a RotaProtegida só
    // abre esta tela com alguém logado.
    final usuario = context.watch<SessaoService>().usuario!;
    return Scaffold(
      appBar: AppBar(title: const Text('Início')),
      drawer: const AppDrawer(),
      body: Center(
        child: Column(
          mainAxisSize: MainAxisSize.min,
          children: [
            const Icon(Icons.waving_hand, size: 56),
            const SizedBox(height: 16),
            Text(
              'Olá, ${usuario.nome}!',
              style: const TextStyle(fontSize: 24, fontWeight: FontWeight.bold),
            ),
            const SizedBox(height: 8),
            Text(usuario.email),
            const SizedBox(height: 24),
            ElevatedButton(
              onPressed: () {
                Navigator.pushNamed(context, AppRoutes.simulados);
              },
              child: const Text('Ver os simulados'),
            ),
          ],
        ),
      ),
    );
  }
}
