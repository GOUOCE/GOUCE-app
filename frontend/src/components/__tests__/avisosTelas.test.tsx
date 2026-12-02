import React from 'react';
import { StyleSheet } from 'react-native';
import { afterEach, beforeEach, describe, expect, it, jest } from '@jest/globals';

import FormularioAvisoScreen from '../../app/(administrador)/avisos/formulario';
import MuralAvisosAdminScreen from '../../app/(administrador)/avisos/index';
import MuralAvisosAlunoScreen from '../../app/(aluno)/(tabs)/avisos';
import { avisoService, type AvisoItem } from '@/services/avisoService';

const renderer = jest.requireActual<any>('react-test-renderer');

const mockPush = jest.fn();
const mockReplace = jest.fn();
const mockBack = jest.fn();
let mockParams: Record<string, string> = {};

jest.mock('expo-router', () => ({
  useRouter: () => ({ push: mockPush, replace: mockReplace, back: mockBack, canGoBack: () => true }),
  useLocalSearchParams: () => mockParams,
  useFocusEffect: (effect: () => void) =>
    jest.requireActual<typeof React>('react').useEffect(effect, [effect]),
}));

jest.mock('react-native-paper', () => {
  const R = jest.requireActual<typeof React>('react');
  const TextInput: any = (props: any) => R.createElement('TextInput', props);
  TextInput.Icon = (props: any) => R.createElement('TextInputIcon', props);
  return {
    Text: (props: any) => R.createElement('Text', props),
    TextInput,
    Button: (props: any) => R.createElement('Button', props, props.children),
  };
});

jest.mock('@/components/ui/CampoTextoRotulado', () => ({
  CampoTextoRotulado: (props: any) =>
    jest.requireActual<typeof React>('react').createElement('TextInput', props),
}));

jest.mock('lucide-react-native', () => ({
  ChevronLeft: 'ChevronLeft',
  Plus: 'Plus',
  Search: 'Search',
  X: 'X',
  Pencil: 'Pencil',
  Trash2: 'Trash2',
}));

jest.mock('@/components/ui/AppPopup', () => ({
  AppPopup: (props: any) => jest.requireActual<typeof React>('react').createElement('AppPopup', props),
}));

jest.mock('@/services/avisoService', () => ({
  avisoService: {
    listarAvisos: jest.fn(),
    publicarAviso: jest.fn(),
    editarAviso: jest.fn(),
    inativarAviso: jest.fn(),
  },
}));

const svc = avisoService as jest.Mocked<typeof avisoService>;

const AVISO_A: AvisoItem = {
  id: 1,
  titulo: 'Alteração no horário da Rota Centro - UFC',
  descricao: 'A saída de amanhã será às 06:45 por manutenção.',
  autorId: 1,
  dataCriacao: '2026-12-02T13:10:00Z',
  dataAtualizacao: null,
};
const AVISO_B: AvisoItem = {
  id: 2,
  titulo: 'Manutenção do ônibus ABC1D23',
  descricao: '<b>negrito</b> não é interpretado',
  autorId: 1,
  dataCriacao: '2026-12-01T10:00:00Z',
  dataAtualizacao: '2026-12-02T10:00:00Z',
};

let raiz: any = null;

async function montar(elemento: React.ReactElement) {
  await renderer.act(async () => {
    raiz = renderer.create(elemento);
  });
  await esperar();
}

async function esperar() {
  await renderer.act(async () => {
    for (let i = 0; i < 6; i += 1) await Promise.resolve();
  });
}

const porId = (id: string) => raiz.root.findAll((n: any) => n.props?.testID === id)[0];

const textos = () =>
  raiz.root
    .findAll((n: any) => n.type === 'Text')
    .map((n: any) => [].concat(n.props.children ?? []).join(''));

const popup = () => raiz.root.findAll((n: any) => n.type === 'AppPopup')[0]?.props;

async function digitar(id: string, valor: string) {
  // O nó mais interno é o TextInput de verdade (o de fora é o CampoTextoAviso).
  const campo = raiz.root
    .findAll((n: any) => n.props?.testID === id && typeof n.props.onChangeText === 'function')
    .pop();
  await renderer.act(async () => {
    campo.props.onChangeText(valor);
  });
}

async function tocar(id: string) {
  // Botões e TouchableOpacity: o nó que carrega o onPress e o testID.
  const alvo = raiz.root.findAll(
    (n: any) => n.props?.testID === id && typeof n.props.onPress === 'function',
  )[0];
  await renderer.act(async () => {
    alvo.props.onPress();
  });
  await esperar();
}

describe('Mural de Avisos - telas (HU-023)', () => {
  beforeEach(() => {
    jest.clearAllMocks();
    mockParams = {};
    svc.listarAvisos.mockResolvedValue([AVISO_A, AVISO_B]);
  });

  afterEach(async () => {
    if (raiz) {
      const alvo = raiz;
      raiz = null;
      await renderer.act(async () => alvo.unmount());
    }
  });

  describe('Formulário de novo aviso', () => {
    it('bloqueia a publicação com campos vazios e destaca os dois', async () => {
      await montar(<FormularioAvisoScreen />);

      await tocar('aviso-publicar');

      expect(svc.publicarAviso).not.toHaveBeenCalled();
      expect(porId('aviso-titulo-erro').props.children).toBe('Título é obrigatório.');
      expect(porId('aviso-descricao-erro').props.children).toBe('Descrição é obrigatória.');
      expect(porId('aviso-titulo-erro').props.children).toBe('Título é obrigatório.');
    });

    it('trata campo só com espaços como vazio', async () => {
      await montar(<FormularioAvisoScreen />);
      await digitar('aviso-titulo', '     ');
      await digitar('aviso-descricao', 'Descrição válida do aviso');

      await tocar('aviso-publicar');

      expect(svc.publicarAviso).not.toHaveBeenCalled();
      expect(porId('aviso-titulo-erro').props.children).toBe('Título é obrigatório.');
    });

    it.each([
      ['título com 2', 'ab', 'Descrição válida', 'aviso-titulo-erro', 'O título deve ter pelo menos 3 caracteres.'],
      ['descrição com 2', 'Título válido', 'ab', 'aviso-descricao-erro', 'A descrição deve ter pelo menos 3 caracteres.'],
    ])('recusa %s caracteres (mínimo) com a mensagem do requisito', async (_n, titulo, descricao, erroId, mensagem) => {
      await montar(<FormularioAvisoScreen />);
      await digitar('aviso-titulo', titulo);
      await digitar('aviso-descricao', descricao);

      await tocar('aviso-publicar');

      expect(svc.publicarAviso).not.toHaveBeenCalled();
      expect(porId(erroId).props.children).toBe(mensagem);
    });

    it('não mostra erro ao apagar um campo: só ao tocar em Publicar', async () => {
      await montar(<FormularioAvisoScreen />);

      await digitar('aviso-titulo', 'abc');
      await digitar('aviso-titulo', '');

      expect(porId('aviso-titulo-erro').props.children).toBe('');
      expect(porId('aviso-descricao-erro').props.children).toBe('');
    });

    it('trava o título em 150 e a descrição em 2000 e pinta o contador de vermelho no limite', async () => {
      await montar(<FormularioAvisoScreen />);
      expect(porId('aviso-titulo').props.maxLength).toBe(150);
      expect(porId('aviso-descricao').props.maxLength).toBe(2000);

      const corDoContador = (texto: string) =>
        StyleSheet.flatten(raiz.root.findAll((n: any) => n.type === 'Text' && [].concat(n.props.children).join('') === texto)[0].props.style).color;

      await digitar('aviso-titulo', 'a'.repeat(149));
      expect(corDoContador('149/150')).not.toBe('#B00020');

      await digitar('aviso-titulo', 'a'.repeat(150));
      await digitar('aviso-descricao', 'b'.repeat(2000));
      expect(corDoContador('150/150')).toBe('#B00020');
      expect(corDoContador('2000/2000')).toBe('#B00020');
    });

    it('tira a quebra de linha do título (Enter vira espaço)', async () => {
      await montar(<FormularioAvisoScreen />);

      await digitar('aviso-titulo', 'Linha um\nLinha dois');

      expect(porId('aviso-titulo').props.value).toBe('Linha um Linha dois');
    });

    it('publica com os textos limpos, mostra "Aviso publicado com sucesso" e volta à lista', async () => {
      svc.publicarAviso.mockResolvedValue(AVISO_A);
      await montar(<FormularioAvisoScreen />);
      await digitar('aviso-titulo', '  Alteração no horário  ');
      await digitar('aviso-descricao', '  A saída será às 06:45.  ');

      await tocar('aviso-publicar');

      expect(svc.publicarAviso).toHaveBeenCalledWith({
        titulo: 'Alteração no horário',
        descricao: 'A saída será às 06:45.',
      });
      expect(popup().visible).toBe(true);
      expect(popup().message).toBe('Aviso publicado com sucesso');

      // o texto continua na tela até ela fechar: limpar antes fazia o formulário piscar vazio
      expect(porId('aviso-titulo').props.value).toBe('  Alteração no horário  ');
      await renderer.act(async () => popup().onConfirm());
      // volta para a lista que já está na pilha; um replace abriria o mural duas vezes
      expect(mockBack).toHaveBeenCalledTimes(1);
      expect(mockReplace).not.toHaveBeenCalled();
    });

    it('publica uma só vez quando o botão é tocado duas vezes seguidas', async () => {
      let liberar: (valor: AvisoItem) => void = () => undefined;
      svc.publicarAviso.mockReturnValue(new Promise<AvisoItem>((resolve) => (liberar = resolve)));
      await montar(<FormularioAvisoScreen />);
      await digitar('aviso-titulo', 'Título válido');
      await digitar('aviso-descricao', 'Descrição válida');

      await renderer.act(async () => {
        porId('aviso-publicar').props.onPress();
        porId('aviso-publicar').props.onPress();
      });
      await renderer.act(async () => liberar(AVISO_A));
      await esperar();

      expect(svc.publicarAviso).toHaveBeenCalledTimes(1);
    });

    it('mantém o texto digitado e avisa quando a API falha', async () => {
      svc.publicarAviso.mockRejectedValue({ message: 'Network Error' });
      await montar(<FormularioAvisoScreen />);
      await digitar('aviso-titulo', 'Título válido');
      await digitar('aviso-descricao', 'Descrição válida');

      await tocar('aviso-publicar');

      expect(popup().type).toBe('error');
      expect(popup().title).toBe('Erro de Conexão');
      expect(porId('aviso-titulo').props.value).toBe('Título válido');
      expect(mockBack).not.toHaveBeenCalled();
    });

    it('pede confirmação ao voltar com texto não publicado', async () => {
      await montar(<FormularioAvisoScreen />);
      await digitar('aviso-titulo', 'Rascunho');

      await tocar('aviso-voltar');

      expect(popup().title).toBe('Sair desta tela?');
      expect(mockBack).not.toHaveBeenCalled();

      await renderer.act(async () => popup().onConfirm());
      expect(mockBack).toHaveBeenCalledTimes(1); // um só toque em voltar depois, e já está no Início
      expect(mockReplace).not.toHaveBeenCalled();
    });
  });

  describe('Formulário de edição', () => {
    beforeEach(() => {
      mockParams = { id: '1' };
    });

    it('abre com o aviso preenchido e salva a alteração', async () => {
      svc.editarAviso.mockResolvedValue({ ...AVISO_A, descricao: 'A saída de amanhã será às 07:00.' });
      await montar(<FormularioAvisoScreen />);

      expect(porId('aviso-titulo').props.value).toBe(AVISO_A.titulo);
      await digitar('aviso-descricao', 'A saída de amanhã será às 07:00.');
      await tocar('aviso-publicar');

      expect(svc.editarAviso).toHaveBeenCalledWith(1, {
        titulo: AVISO_A.titulo,
        descricao: 'A saída de amanhã será às 07:00.',
      });
      expect(popup().message).toBe('Aviso atualizado com sucesso');
    });

    it('pede confirmação ao sair da edição com alteração não salva, e não pede sem alteração', async () => {
      await montar(<FormularioAvisoScreen />);

      await tocar('aviso-voltar'); // sem mexer em nada: sai direto
      expect(popup().visible).toBe(false);
      expect(mockBack).toHaveBeenCalledTimes(1);

      mockBack.mockClear();
      await digitar('aviso-descricao', 'Texto alterado e ainda não salvo.');
      await tocar('aviso-voltar');

      expect(popup().title).toBe('Sair desta tela?');
      expect(mockBack).not.toHaveBeenCalled();
    });

    it('avisa quando o aviso já foi inativado e volta para a lista', async () => {
      svc.listarAvisos.mockResolvedValue([AVISO_B]);
      await montar(<FormularioAvisoScreen />);

      expect(popup().title).toBe('Aviso não encontrado');
      await renderer.act(async () => popup().onConfirm());
      expect(mockBack).toHaveBeenCalledTimes(1);
      expect(mockReplace).not.toHaveBeenCalled();
    });
  });

  describe('Lista do administrador', () => {
    it('mostra os avisos com título, descrição e ações de editar e inativar', async () => {
      await montar(<MuralAvisosAdminScreen />);

      const t = textos();
      expect(t).toContain(AVISO_A.titulo);
      expect(t).toContain(AVISO_A.descricao);
      expect(t).toContain('<b>negrito</b> não é interpretado'); // texto puro
      expect(t.some((x: string) => x.includes('Publicado em 02/12/2026 às 10:10'))).toBe(true);
      expect(t.some((x: string) => x.includes('Editado em 02/12/2026 às 07:00'))).toBe(true);
      expect(porId('aviso-editar-1')).toBeDefined();
      expect(porId('aviso-inativar-2')).toBeDefined();
    });

    it('mostra o estado vazio quando não há avisos', async () => {
      svc.listarAvisos.mockResolvedValue([]);
      await montar(<MuralAvisosAdminScreen />);

      expect(porId('avisos-vazio').props.children).toBe('Nenhum aviso publicado.');
    });

    it('abre o formulário de novo aviso e o de edição', async () => {
      await montar(<MuralAvisosAdminScreen />);

      await tocar('avisos-novo');
      await tocar('aviso-editar-2');

      expect(mockPush).toHaveBeenNthCalledWith(1, '/(administrador)/avisos/formulario');
      expect(mockPush).toHaveBeenNthCalledWith(2, {
        pathname: '/(administrador)/avisos/formulario',
        params: { id: '2' },
      });
    });

    it('inativa depois de confirmar, recarrega a lista e avisa o sucesso', async () => {
      svc.inativarAviso.mockResolvedValue(undefined);
      await montar(<MuralAvisosAdminScreen />);

      await tocar('aviso-inativar-2');
      expect(popup().title).toBe('Inativar aviso?');
      expect(svc.inativarAviso).not.toHaveBeenCalled();

      svc.listarAvisos.mockResolvedValue([AVISO_A]);
      await renderer.act(async () => popup().onConfirm());
      await esperar();

      expect(svc.inativarAviso).toHaveBeenCalledWith(2);
      expect(popup().message).toBe('Aviso inativado com sucesso');
      expect(textos()).not.toContain(AVISO_B.titulo);
    });

    it('não inativa quando a confirmação é cancelada', async () => {
      await montar(<MuralAvisosAdminScreen />);
      await tocar('aviso-inativar-1');

      await renderer.act(async () => popup().onDismiss());

      expect(svc.inativarAviso).not.toHaveBeenCalled();
      expect(popup().visible).toBe(false);
    });

    it('mostra erro de conexão e oferece tentar de novo quando a lista falha', async () => {
      svc.listarAvisos.mockRejectedValue({ message: 'Network Error' });
      await montar(<MuralAvisosAdminScreen />);

      expect(popup().title).toBe('Erro de Conexão');
      expect(porId('avisos-tentar-novamente')).toBeDefined();
    });
  });

  describe('Mural do aluno', () => {
    it('mostra os avisos ativos sem ações de gerenciamento', async () => {
      await montar(<MuralAvisosAlunoScreen />);

      expect(textos()).toContain(AVISO_A.titulo);
      expect(textos()).toContain(AVISO_B.titulo);
      expect(raiz.root.findAll((n: any) => n.props?.testID === 'aviso-editar-1')).toHaveLength(0);
      expect(raiz.root.findAll((n: any) => n.props?.testID === 'aviso-inativar-1')).toHaveLength(0);
    });

    it('informa que não há avisos quando o mural está vazio', async () => {
      svc.listarAvisos.mockResolvedValue([]);
      await montar(<MuralAvisosAlunoScreen />);

      expect(porId('mural-vazio').props.children).toBe('Nenhum aviso publicado no momento.');
    });

    it('mostra sozinho o aviso publicado depois, sem recarregar, e mantém a lista se a atualização falhar', async () => {
      jest.useFakeTimers();
      try {
        svc.listarAvisos.mockResolvedValue([AVISO_B]);
        await montar(<MuralAvisosAlunoScreen />);
        expect(textos()).not.toContain(AVISO_A.titulo);

        svc.listarAvisos.mockResolvedValue([AVISO_A, AVISO_B]);
        await renderer.act(async () => {
          jest.advanceTimersByTime(8000);
        });
        await esperar();
        expect(textos()).toContain(AVISO_A.titulo);

        svc.listarAvisos.mockRejectedValue({ message: 'Network Error' });
        await renderer.act(async () => {
          jest.advanceTimersByTime(8000);
        });
        await esperar();
        expect(textos()).toContain(AVISO_A.titulo); // sem trocar a lista por erro
        expect(raiz.root.findAll((n: any) => n.props?.testID === 'mural-erro')).toHaveLength(0);
      } finally {
        jest.useRealTimers();
      }
    });

    it('busca por título na API depois que a pessoa para de digitar', async () => {
      jest.useFakeTimers();
      try {
        await montar(<MuralAvisosAlunoScreen />);
        svc.listarAvisos.mockClear();
        svc.listarAvisos.mockResolvedValue([AVISO_B]);

        await digitar('mural-busca', 'manut');
        await renderer.act(async () => {
          jest.advanceTimersByTime(400);
        });
        await esperar();

        expect(svc.listarAvisos).toHaveBeenCalledWith('manut');
        expect(textos()).toContain(AVISO_B.titulo);
        expect(textos()).not.toContain(AVISO_A.titulo);
      } finally {
        jest.useRealTimers();
      }
    });

    it('mostra o erro e recarrega ao tentar de novo', async () => {
      svc.listarAvisos.mockRejectedValueOnce({ message: 'Network Error' });
      await montar(<MuralAvisosAlunoScreen />);
      expect(porId('mural-erro')).toBeDefined();

      svc.listarAvisos.mockResolvedValue([AVISO_A]);
      await tocar('mural-tentar-novamente');

      expect(textos()).toContain(AVISO_A.titulo);
    });
  });
});
