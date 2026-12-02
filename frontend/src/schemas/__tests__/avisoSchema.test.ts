import { avisoSchema } from '../avisoSchema';

const validar = (titulo: string, descricao: string) => avisoSchema.safeParse({ titulo, descricao });
// Uma mensagem por campo, a primeira, que é a que o formulário mostra.
const mensagens = (r: ReturnType<typeof validar>) => {
  if (r.success) return [];
  const vistos = new Set<string>();
  return r.error.issues
    .filter((i) => !vistos.has(String(i.path[0])) && vistos.add(String(i.path[0])))
    .map((i) => `${String(i.path[0])}: ${i.message}`);
};

describe('avisoSchema (HU-023)', () => {
  it('aceita título e descrição válidos e tira os espaços das pontas', () => {
    const r = validar('  Manutenção   na Rota Centro ', '  O ônibus passa por manutenção.  ');
    expect(r.success).toBe(true);
    if (r.success) {
      expect(r.data.titulo).toBe('Manutenção na Rota Centro');
      expect(r.data.descricao).toBe('O ônibus passa por manutenção.');
    }
  });

  it('mantém as quebras de linha da descrição', () => {
    const r = validar('Aviso', 'Linha 1\n\nLinha 2');
    expect(r.success && r.data.descricao).toBe('Linha 1\n\nLinha 2');
  });

  it.each([
    ['vazio', ''],
    ['só espaços', '     '],
  ])('trata título %s como obrigatório', (_nome, valor) => {
    expect(mensagens(validar(valor, 'Descrição válida'))).toEqual(['titulo: Título é obrigatório.']);
  });

  it.each([
    ['vazia', ''],
    ['só espaços', '     '],
  ])('trata descrição %s como obrigatória', (_nome, valor) => {
    expect(mensagens(validar('Título válido', valor))).toEqual(['descricao: Descrição é obrigatória.']);
  });

  it('respeita os limites do título (3 a 150)', () => {
    expect(mensagens(validar('ab', 'Descrição válida'))).toEqual(['titulo: O título deve ter pelo menos 3 caracteres.']);
    expect(validar('abc', 'Descrição válida').success).toBe(true);
    expect(validar('a'.repeat(150), 'Descrição válida').success).toBe(true);
    expect(mensagens(validar('a'.repeat(151), 'Descrição válida'))).toEqual([
      'titulo: O título deve ter no máximo 150 caracteres.',
    ]);
  });

  it('respeita os limites da descrição (3 a 2000)', () => {
    expect(mensagens(validar('Título', 'ab'))).toEqual(['descricao: A descrição deve ter pelo menos 3 caracteres.']);
    expect(validar('Título', 'abc').success).toBe(true);
    expect(validar('Título', 'a'.repeat(2000)).success).toBe(true);
    expect(mensagens(validar('Título', 'a'.repeat(2001)))).toEqual([
      'descricao: A descrição deve ter no máximo 2000 caracteres.',
    ]);
  });

  it('conta o título depois de juntar espaços repetidos', () => {
    const comEspacosExtras = `${'a'.repeat(75)}          ${'b'.repeat(75)}`; // 75 + 10 espaços + 75 = 160 cru, 151 limpo
    expect(mensagens(validar(comEspacosExtras, 'Descrição válida'))).toEqual([
      'titulo: O título deve ter no máximo 150 caracteres.',
    ]);
  });
});
