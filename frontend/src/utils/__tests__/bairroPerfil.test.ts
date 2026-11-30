import {
  bairroInicialDoPerfil,
  idDoBairroPeloNome,
  nomesDeBairrosAtivos,
} from '../bairroPerfil';

const bairros = [
  { id: 2, nome: 'Croatá', ativo: true, pontos: [] },
  { id: 1, nome: 'Centro', ativo: true, pontos: [] },
  { id: 3, nome: 'Planalto', ativo: false, pontos: [] },
];

describe('bairroPerfil (issue #557)', () => {
  it('lista só os bairros ativos cadastrados, em ordem alfabética', () => {
    expect(nomesDeBairrosAtivos(bairros)).toEqual(['Centro', 'Croatá']);
  });

  it('acha o id numérico pelo nome e ignora bairro inativo ou inexistente', () => {
    expect(idDoBairroPeloNome(bairros, 'Croatá')).toBe(2);
    expect(idDoBairroPeloNome(bairros, ' centro ')).toBe(1);
    expect(idDoBairroPeloNome(bairros, 'Planalto')).toBeNull();
    expect(idDoBairroPeloNome(bairros, 'Serra')).toBeNull();
  });

  it('mostra o bairro do perfil e deixa o campo vazio quando não há (sem valor fixo)', () => {
    expect(bairroInicialDoPerfil({ bairro: 'Centro' })).toBe('Centro');
    expect(bairroInicialDoPerfil({ bairro: null })).toBe('');
    expect(bairroInicialDoPerfil(undefined)).toBe('');
  });
});
