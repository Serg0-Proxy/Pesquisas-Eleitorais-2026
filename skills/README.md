# Skills do projeto

Quatro skills que carregam os procedimentos do `PLANO.md` para o Claude. Cada pasta tem um `SKILL.md`.

| Skill | Quando usar | Tipo de chat |
|---|---|---|
| `pesquisas-adicionar` | Incluir, achar ou corrigir pesquisas | Dados |
| `pesquisas-auditar` | Conferir se o CSV está completo e certo | Auditoria |
| `pesquisas-dashboard` | Mudar código, visual ou interface | Código |
| `pesquisas-entregar` | Rodar as checagens e gerar a entrega | Qualquer um, no fim |

## Como instalar no Claude
1. Gere um zip por skill, com a pasta da skill na raiz do zip (por exemplo `pesquisas-adicionar/SKILL.md`). Os zips prontos acompanham a entrega.
2. Em Settings, ative "Code execution and file creation" (Capabilities).
3. Abra Customize > Skills > "+" e envie cada zip. Ative as quatro.
4. Teste com "Adicione esta pesquisa: ..." e confira se o Claude cita a skill.

Se a sua conta não mostrar o envio de skills, use o plano B: ponha os quatro `SKILL.md` no conhecimento do projeto, ao lado do `PLANO.md`, e mantenha as instruções do projeto curtas (modelo no `PLANO.md`, seção 14).

## Manutenção
Se uma regra mudar no `PLANO.md`, atualize o `SKILL.md` correspondente no mesmo commit. As skills não substituem o `PLANO.md`: elas resumem o procedimento de cada tipo de tarefa.
