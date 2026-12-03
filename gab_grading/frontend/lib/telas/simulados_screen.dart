import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../models/simulado.dart';
import '../routes.dart';
import '../services/simulado_service.dart';
import '../widgets/app_drawer.dart';

// A lista dos simulados de quem está logado, vinda da API. No alto, o campo de
// busca; embaixo, a lista, com quatro estados, um de cada vez: carregando,
// erro, lista vazia e a lista. O + abre o formulário de um simulado novo, e o
// toque, o detalhe (que edita e exclui).
class SimuladosScreen extends StatefulWidget {
  const SimuladosScreen({super.key});

  @override
  State<SimuladosScreen> createState() => _SimuladosScreenState();
}

class _SimuladosScreenState extends State<SimuladosScreen> {
  // O pedido à API: nasce UMA vez, quando a tela nasce, e só é refeito pelo
  // pedirDeNovo. Criado dentro do build, sairia de novo a cada redesenho.
  late Future<List<Simulado>> simulados;

  // A busca de agora ('' = a lista inteira) e o campo onde ela é digitada. A
  // tela não filtra nada sozinha: a busca vai para a API (RN-14).
  String busca = '';
  final campoDaBusca = TextEditingController();

  @override
  void initState() {
    super.initState();
    simulados = context.read<SimuladoService>().listar();
  }

  // Pede a lista de novo, com a busca de agora: o Tentar de novo, a busca e a
  // volta de uma tela que mudou os simulados (fechou com true) fazem a mesma
  // coisa.
  void pedirDeNovo() {
    setState(() {
      simulados = context.read<SimuladoService>().listar(busca: busca);
    });
  }

  // O Enter do campo: guarda o texto, sem os espaços das pontas, e pede de
  // novo. Um pedido por busca, e não um por letra.
  void buscar(String texto) {
    busca = texto.trim();
    pedirDeNovo();
  }

  // O X do campo: apaga o texto e volta à lista inteira.
  void limparABusca() {
    campoDaBusca.clear();
    buscar('');
  }

  @override
  void dispose() {
    campoDaBusca.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(title: const Text('Simulados')),
      drawer: const AppDrawer(),
      // O campo de busca fica no alto, e a lista ocupa o resto (Expanded).
      body: Column(
        children: [
          Padding(
            padding: const EdgeInsets.fromLTRB(16, 12, 16, 4),
            child: TextField(
              controller: campoDaBusca,
              decoration: InputDecoration(
                labelText: 'Buscar pela identificação',
                prefixIcon: const Icon(Icons.search),
                suffixIcon: IconButton(
                  tooltip: 'Limpar a busca',
                  icon: const Icon(Icons.clear),
                  onPressed: limparABusca,
                ),
                border: const OutlineInputBorder(),
              ),
              // O Enter do teclado vira a lupa, e chama o buscar.
              textInputAction: TextInputAction.search,
              onSubmitted: buscar,
            ),
          ),
          Expanded(child: lista()),
        ],
      ),
      // O + abre o formulário vazio. Ele fecha com true quando salvou: aí, a
      // lista pede de novo, e o simulado novo aparece.
      floatingActionButton: FloatingActionButton(
        tooltip: 'Novo simulado',
        onPressed: () async {
          final salvou = await Navigator.pushNamed(context, AppRoutes.formulario);
          if (salvou == true) {
            pedirDeNovo();
          }
        },
        child: const Icon(Icons.add),
      ),
    );
  }

  // A lista e os seus quatro estados. O FutureBuilder espera a resposta do
  // pedido (simulados) e roda o builder de novo quando ela chega.
  Widget lista() {
    return FutureBuilder<List<Simulado>>(
      future: simulados,
      builder: (context, snapshot) {
        // 1. Carregando: a resposta ainda não chegou.
        if (snapshot.connectionState == ConnectionState.waiting) {
          return const Center(child: CircularProgressIndicator());
        }
        // 2. Erro: a API recusou, ou nem respondeu.
        if (snapshot.hasError) {
          return Center(
            child: Column(
              mainAxisSize: MainAxisSize.min,
              children: [
                const Icon(Icons.cloud_off, size: 56),
                const SizedBox(height: 16),
                const Text('Não consegui carregar os simulados'),
                const SizedBox(height: 8),
                Text(
                  '${snapshot.error}',
                  style: const TextStyle(color: Colors.red),
                ),
                const SizedBox(height: 16),
                ElevatedButton(
                  onPressed: pedirDeNovo,
                  child: const Text('Tentar de novo'),
                ),
              ],
            ),
          );
        }
        final lista = snapshot.data!;
        // 3. Vazia: o pedido deu certo, mas não há simulado nenhum. Com uma
        // busca, a frase diz o que foi procurado.
        if (lista.isEmpty) {
          final frase = busca.isEmpty
              ? 'Nenhum simulado ainda.'
              : 'Nenhum simulado com "$busca" na identificação.';
          return Center(child: Text(frase));
        }
        // 4. A lista: um ListTile por simulado. O toque abre o detalhe e leva
        // só o id: a tela do simulado busca o simulado de agora na API. O
        // await espera o detalhe fechar: com true (editou ou excluiu), a
        // lista pede de novo, com a mesma busca.
        return ListView.builder(
          itemCount: lista.length,
          itemBuilder: (context, i) {
            final simulado = lista[i];
            return ListTile(
              leading: const Icon(Icons.assignment_turned_in_outlined),
              title: Text(simulado.identificacao),
              subtitle: Text(simulado.dataFormatada),
              trailing: const Icon(Icons.chevron_right),
              onTap: () async {
                final mudou = await Navigator.pushNamed(
                  context,
                  AppRoutes.simulado,
                  arguments: simulado.id,
                );
                if (mudou == true) {
                  pedirDeNovo();
                }
              },
            );
          },
        );
      },
    );
  }
}
