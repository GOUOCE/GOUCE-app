import type { BairroItem } from '@/services/bairroService';

/** Nomes dos bairros ativos, em ordem alfabética, para o seletor do Editar Perfil (issue #557). */
export function nomesDeBairrosAtivos(bairros: BairroItem[]): string[] {
  return bairros
    .filter((bairro) => bairro.ativo && bairro.nome.trim() !== '')
    .map((bairro) => bairro.nome.trim())
    .sort((a, b) => a.localeCompare(b, 'pt-BR'));
}

/** Id numérico do bairro escolhido pelo nome, ou `null` se o nome não está na lista de ativos. */
export function idDoBairroPeloNome(bairros: BairroItem[], nome: string): number | null {
  const alvo = nome.trim().toLocaleLowerCase('pt-BR');
  const achado = bairros.find(
    (bairro) => bairro.ativo && bairro.nome.trim().toLocaleLowerCase('pt-BR') === alvo,
  );
  return achado ? Number(achado.id) : null;
}

/** Bairro mostrado ao abrir a tela: o do perfil; sem bairro, o campo fica vazio (nunca um valor fixo). */
export function bairroInicialDoPerfil(perfil?: { bairro?: string | null } | null): string {
  return (perfil?.bairro ?? '').trim();
}
