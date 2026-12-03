import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../routes.dart';
import '../services/sessao_service.dart';
import '../tema.dart';
import '../widgets/app_drawer.dart';
import '../widgets/logotipo.dart';

// A tela inicial: o painel com os atalhos para o que o professor faz no
// sistema. Quem está logado vem da sessão, e não de um construtor.
class InicioScreen extends StatelessWidget {
  const InicioScreen({super.key});

  @override
  Widget build(BuildContext context) {
    // context.watch (dentro do build) observa a sessão: se ela mudar, a tela
    // se redesenha. O ! diz que o usuário não é null aqui: a RotaProtegida só
    // abre esta tela com alguém logado.
    final usuario = context.watch<SessaoService>().usuario!;
    return Scaffold(
      appBar: AppBar(title: const Logotipo(tamanho: 30)),
      drawer: const AppDrawer(),
      body: SingleChildScrollView(
        padding: const EdgeInsets.all(24),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Text(
              'Olá, ${usuario.nome}!',
              style: const TextStyle(fontSize: 26, fontWeight: FontWeight.bold, color: Cores.marinho),
            ),
            const SizedBox(height: 4),
            Text(usuario.email, style: const TextStyle(color: Colors.black54)),
            const SizedBox(height: 8),
            const Text('Gerencie seus simulados, suas turmas e as correções.'),
            const SizedBox(height: 24),
            // Wrap põe os cartões lado a lado e quebra a linha quando a tela é
            // estreita (no celular, um embaixo do outro).
            Wrap(
              spacing: 16,
              runSpacing: 16,
              children: const [
                _Atalho(
                  icone: Icons.assignment_turned_in_outlined,
                  titulo: 'Simulados',
                  descricao: 'O gabarito de cada prova',
                  acao: 'Ver os simulados',
                  rota: AppRoutes.simulados,
                ),
                _Atalho(
                  icone: Icons.groups_outlined,
                  titulo: 'Turmas',
                  descricao: 'As turmas e os alunos',
                  acao: 'Ver as turmas',
                  rota: AppRoutes.turmas,
                ),
                // A correção começa num simulado: o atalho abre a lista deles.
                _Atalho(
                  icone: Icons.fact_check_outlined,
                  titulo: 'Corrigir',
                  descricao: 'Escolha o simulado e a turma',
                  acao: 'Corrigir um simulado',
                  rota: AppRoutes.simulados,
                  correcao: true,
                ),
              ],
            ),
          ],
        ),
      ),
    );
  }
}

// Um cartão de atalho do painel. O _ no nome deixa a classe privada a este
// arquivo: só o início usa. O da correção ganha o verde (correcao: true).
class _Atalho extends StatelessWidget {
  const _Atalho({
    required this.icone,
    required this.titulo,
    required this.descricao,
    required this.acao,
    required this.rota,
    this.correcao = false,
  });

  final IconData icone;
  final String titulo;
  final String descricao;
  final String acao;
  final String rota;
  final bool correcao;

  @override
  Widget build(BuildContext context) {
    final cor = correcao ? Cores.verde : Cores.azul;
    return SizedBox(
      width: 240,
      child: Card(
        color: correcao ? const Color(0xFFE3F3EA) : Cores.cartao,
        // InkWell deixa o cartão inteiro tocável, com a ondinha do toque.
        child: InkWell(
          borderRadius: BorderRadius.circular(16),
          onTap: () => Navigator.pushNamed(context, rota),
          child: Padding(
            padding: const EdgeInsets.all(20),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Icon(icone, color: cor, size: 32),
                const SizedBox(height: 12),
                Text(titulo, style: const TextStyle(fontSize: 18, fontWeight: FontWeight.bold, color: Cores.marinho)),
                const SizedBox(height: 4),
                Text(descricao, style: const TextStyle(color: Colors.black54)),
                const SizedBox(height: 12),
                Text(acao, style: TextStyle(color: cor, fontWeight: FontWeight.w600)),
              ],
            ),
          ),
        ),
      ),
    );
  }
}
