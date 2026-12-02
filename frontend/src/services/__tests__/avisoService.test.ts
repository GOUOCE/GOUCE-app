import { avisoService } from '../avisoService';
import { api } from '../../api/api';

jest.mock('../../api/api', () => ({
  api: { get: jest.fn(), post: jest.fn(), patch: jest.fn(), delete: jest.fn() },
}));

const mockApi = api as jest.Mocked<typeof api>;

const linhaApi = {
  id: 7,
  titulo: 'Rota Centro',
  descricao: 'Saída às 06:45.',
  conteudo: 'Saída às 06:45.',
  autor_id: 1,
  data_criacao: '2026-12-02T13:10:32Z',
  data_atualizacao: null,
  ativo: true,
};

describe('avisoService (HU-023)', () => {
  beforeEach(() => jest.clearAllMocks());

  it('lista os avisos sem filtro quando a busca está vazia', async () => {
    mockApi.get.mockResolvedValue({ data: [linhaApi] });

    const lista = await avisoService.listarAvisos('   ');

    expect(mockApi.get).toHaveBeenCalledWith('/avisos', { params: undefined });
    expect(lista).toEqual([
      {
        id: 7,
        titulo: 'Rota Centro',
        descricao: 'Saída às 06:45.',
        autorId: 1,
        dataCriacao: '2026-12-02T13:10:32Z',
        dataAtualizacao: null,
      },
    ]);
  });

  it('manda a busca por título para a API sem espaços nas pontas', async () => {
    mockApi.get.mockResolvedValue({ data: [] });

    await avisoService.listarAvisos('  centro ');

    expect(mockApi.get).toHaveBeenCalledWith('/avisos', { params: { titulo: 'centro' } });
  });

  it('devolve lista vazia quando a resposta não é uma lista', async () => {
    mockApi.get.mockResolvedValue({ data: null });
    expect(await avisoService.listarAvisos()).toEqual([]);
  });

  it('publica, edita e inativa pelos endpoints da API', async () => {
    mockApi.post.mockResolvedValue({ data: { data: linhaApi } });
    mockApi.patch.mockResolvedValue({ data: { data: { ...linhaApi, descricao: 'Nova' } } });
    mockApi.delete.mockResolvedValue({ data: {} });

    const publicado = await avisoService.publicarAviso({ titulo: 'Rota Centro', descricao: 'Saída às 06:45.' });
    const editado = await avisoService.editarAviso(7, { descricao: 'Nova' });
    await avisoService.inativarAviso(7);

    expect(mockApi.post).toHaveBeenCalledWith('/avisos', { titulo: 'Rota Centro', descricao: 'Saída às 06:45.' });
    expect(mockApi.patch).toHaveBeenCalledWith('/avisos/7', { descricao: 'Nova' });
    expect(mockApi.delete).toHaveBeenCalledWith('/avisos/7');
    expect(publicado.id).toBe(7);
    expect(editado.descricao).toBe('Nova');
  });
});
