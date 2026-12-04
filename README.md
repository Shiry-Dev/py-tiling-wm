# Python Tiling WM — MVP v0.3.0

Windows 10/11 (borda nativa somente no Windows 11), Python 3.10+ nativo, sem pip. Não execute no WSL. Teste manualmente antes de instalar a inicialização automática. Respeite políticas corporativas.

## Instalação

Extraia em `Documents\ws-dev\py-tiling-wm`. Abra PowerShell nessa pasta e execute `python main.py`. O programa organiza imediatamente as janelas elegíveis do monitor primário. Para sair normalmente use Ctrl+Alt+F10. Para iniciar após login execute `.\install.ps1`; se a política impedir scripts, solicite autorização ou crie um atalho autorizado para pythonw.exe com o caminho absoluto de main.py e diretório de trabalho do projeto. `.\uninstall.ps1` remove o atalho, não encerra o processo. Erros ficam em wm.log.

## Atalhos padrão

Todos usam Ctrl+Alt físicos (ou modificadores emitidos pelo remapeador, se compatíveis).

| Tecla adicional | Ação |
| --- | --- |
| H/J/K/L | Foco esquerda/baixo/cima/direita |
| Shift+H/J/K/L | Troca de posição com vizinho |
| B | Próxima divisão lado a lado |
| V | Próxima divisão acima/abaixo |
| Left/Right | Reduz/aumenta largura |
| Down/Up | Reduz/aumenta altura |
| Space | Floating da janela focada |
| F | Fullscreen da janela focada (alterna) |
| F9 | Suspende/retoma tiling |
| F10 | Encerra e tenta restaurar posições |

Split define a orientação da próxima janela inserida junto à última janela gerenciada focada. Resize altera a proporção do ancestral mais próximo com orientação compatível. Floating retira a janela da árvore e tenta restaurar sua posição anterior. Toggle restaura posições conhecidas e recria a árvore ao retomar. Atalhos continuam registrados quando suspenso.

## Configuração

Edite config.json; as mudanças são aplicadas ao salvar (veja v0.3.0). `modifier`: lista de ctrl, alt, shift, win. `inner_gap` e `outer_gap`: pixels não negativos. `poll_ms`: intervalo de descoberta, mínimo 100. `default_split`: horizontal (lado a lado) ou vertical (empilhado). `exclude_classes`: classes Win32 ignoradas. `bindings`: tecla adicional ou shift+tecla, com comandos da configuração padrão. Letras, dígitos, space, setas e F1–F24 são aceitos. Exemplo: `"shift+b": "split vertical"`. Resize recebe width/height e fração, por exemplo `"right": "resize width 0.1"`. Proporções limitadas a 15–85%. Se algum atalho estiver ocupado, a inicialização falha e registra erro. Evite atalhos reservados do Windows.

## Limitações

Apenas monitor primário e desktop visível; não há workspaces próprios. Polling em vez de hooks de janela. Janelas minimizadas, maximizadas, sem título, não redimensionáveis, diálogos com owner e classes excluídas não são gerenciadas. Aplicativos podem recusar foco ou dimensões. Arrastar manualmente não dispara novo tiling até mudança da árvore. Troca direcional troca folhas, não move subárvores. Não há barra nem persistência. Restauração é best effort: janelas removidas da árvore, encerramento forçado e falhas podem deixar posições alteradas; nenhuma janela é ocultada pelo programa. Testes do motor independentes do Windows: `python -m unittest -v`. Integração Win32 não testada em teclado/desktop real.

## v0.2.1 — desktops nativos

Cada GUID de desktop possui árvore e split pendente próprios. Trocar foco ou desktop não reconstrói a árvore. Ctrl+Alt+B/V arma apenas o próximo split naquele desktop, ancorado na janela selecionada. Janelas minimizadas mantêm sua vaga. A orientação padrão volta após consumir o split. Sem novas dependências. Janelas fixadas em todos os desktops e transições do Explorer ainda precisam de validação em Windows real. Estado em memória, não persistido entre reinícios.

## Borda da janela ativa

Configure `active_border.enabled` e `active_border.color` (`#RRGGBB`, padrão `#FF9800`) no config.json e reinicie. A borda acompanha o foco das janelas elegíveis, sem alterar o layout. F9 e F10 removem o destaque. A API DWM do Windows 11 controla a cor, não a espessura; alguns aplicativos podem ignorá-la. Atualização por polling e após comandos de foco. Integração real ainda precisa de validação no Windows.

## v0.3.0 — recarga de configuração e fullscreen

**Recarga:** o programa verifica `config.json` a cada ciclo de polling. Ao salvar uma alteração, a nova configuração é validada por inteiro e só então aplicada: gaps, `poll_ms`, `default_split`, `exclude_classes`, `active_border`, `modifier` e `bindings`. Se o arquivo for inválido (JSON quebrado, valor fora do limite, comando desconhecido, atalho duplicado ou ocupado), a configuração anterior continua ativa e o motivo vai para o wm.log. Janelas já abertas são reposicionadas com os novos gaps. A validação agora também ocorre na inicialização para comandos e atalhos duplicados.

**Fullscreen (Ctrl+Alt+F):** a janela focada passa a cobrir o monitor inteiro, inclusive a barra de tarefas, e fica acima das demais. Um segundo Ctrl+Alt+F devolve a janela à sua vaga no layout (ou à posição anterior, se for floating). A barra de título da janela continua visível. Cada desktop virtual tem seu próprio fullscreen. Com fullscreen ativo naquele desktop, os demais atalhos de layout (foco, troca, resize, split, floating) são ignorados até sair. Janelas novas continuam entrando na árvore e são posicionadas atrás. F9, F10 e minimizar a janela também encerram o fullscreen. Para mudar a tecla, use `"f": "fullscreen"` em `bindings`.

Não validado em Windows real: apenas os testes de configuração e geometria rodam fora do Windows.

## v0.2.3 — estabilidade

Ctrl+C encerra sem traceback de KeyboardInterrupt, preservando a limpeza existente. A borda é automaticamente desabilitada em builds anteriores a 22000, sem modificar config.json. O wm.log registra a versão do Windows, inicialização e finalização do processo. A compatibilidade do tiling com Windows 10 ainda está em validação.
