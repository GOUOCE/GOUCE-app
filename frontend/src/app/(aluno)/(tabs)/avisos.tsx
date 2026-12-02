import React, { useEffect, useRef, useState } from 'react';
import { ActivityIndicator, FlatList, RefreshControl, StyleSheet, TouchableOpacity, View } from 'react-native';
import { Text, TextInput } from 'react-native-paper';
import { useFocusEffect } from 'expo-router';
import { Search, X } from 'lucide-react-native';

import { avisoService, AvisoItem } from '@/services/avisoService';
import { CardAviso } from '@/components/avisos/CardAviso';
import { getErrorMessage } from '@/utils/errorUtils';

const ATRASO_BUSCA_MS = 350;
const INTERVALO_ATUALIZACAO_MS = 8000;

export default function MuralAvisosAlunoScreen() {
  const [busca, setBusca] = useState('');
  const [buscaAplicada, setBuscaAplicada] = useState('');
  const [avisos, setAvisos] = useState<AvisoItem[]>([]);
  const [carregando, setCarregando] = useState(true);
  const [atualizando, setAtualizando] = useState(false);
  const [erro, setErro] = useState<string | null>(null);
  const ultimaRequisicao = useRef(0);

  // A busca só vai para a API depois que a pessoa para de digitar.
  useEffect(() => {
    const espera = setTimeout(() => setBuscaAplicada(busca.trim()), ATRASO_BUSCA_MS);
    return () => clearTimeout(espera);
  }, [busca]);

  /** `silencioso`: atualização automática, que não mostra carregando nem troca a lista por um erro. */
  const carregar = React.useCallback(
    async (opcoes: { puxou?: boolean; silencioso?: boolean } = {}) => {
      const numero = ++ultimaRequisicao.current;
      if (opcoes.puxou) setAtualizando(true);
      try {
        const lista = await avisoService.listarAvisos(buscaAplicada);
        if (numero !== ultimaRequisicao.current) return;
        setAvisos(lista);
        setErro(null);
      } catch (e) {
        if (numero !== ultimaRequisicao.current) return;
        if (!opcoes.silencioso) setErro(getErrorMessage(e, 'Não foi possível carregar os avisos.'));
      } finally {
        if (numero === ultimaRequisicao.current) {
          setCarregando(false);
          setAtualizando(false);
        }
      }
    },
    [buscaAplicada],
  );

  // Com a aba aberta, busca ao entrar e depois a cada poucos segundos: avisos publicados,
  // editados ou inativados pelo administrador aparecem sem o aluno recarregar a tela.
  useFocusEffect(
    React.useCallback(() => {
      carregar();
      const intervalo = setInterval(() => carregar({ silencioso: true }), INTERVALO_ATUALIZACAO_MS);
      return () => clearInterval(intervalo);
    }, [carregar]),
  );

  const cabecalho = (
    <View style={styles.searchContainer}>
      <TextInput
        placeholder="Buscar por título"
        testID="mural-busca"
        value={busca}
        onChangeText={setBusca}
        mode="outlined"
        dense
        outlineStyle={styles.searchOutline}
        left={<TextInput.Icon icon={() => <Search size={20} color="#666" />} />}
        right={
          busca ? <TextInput.Icon icon={() => <X size={18} color="#666" />} onPress={() => setBusca('')} /> : undefined
        }
        style={styles.searchInput}
      />
    </View>
  );

  const vazio = carregando ? (
    <ActivityIndicator style={styles.carregando} color="#3e5f90" />
  ) : erro ? (
    <View style={styles.estado} testID="mural-erro">
      <Text style={styles.textoEstado}>{erro}</Text>
      <TouchableOpacity onPress={() => carregar()} style={styles.tentar} testID="mural-tentar-novamente">
        <Text style={styles.tentarTexto}>Tentar novamente</Text>
      </TouchableOpacity>
    </View>
  ) : (
    <Text style={styles.textoEstado} testID="mural-vazio">
      {buscaAplicada ? 'Nenhum aviso encontrado para a busca.' : 'Nenhum aviso publicado no momento.'}
    </Text>
  );

  return (
    <View style={styles.container}>
      <Text variant="headlineSmall" style={styles.titulo}>
        Mural de Avisos
      </Text>

      <FlatList
        data={erro ? [] : avisos}
        keyExtractor={(aviso) => String(aviso.id)}
        renderItem={({ item }) => <CardAviso aviso={item} />}
        ListHeaderComponent={cabecalho}
        ListEmptyComponent={vazio}
        contentContainerStyle={styles.conteudo}
        showsVerticalScrollIndicator={false}
        keyboardShouldPersistTaps="handled"
        refreshControl={<RefreshControl refreshing={atualizando} onRefresh={() => carregar({ puxou: true })} />}
      />
    </View>
  );
}

const styles = StyleSheet.create({
  container: { flex: 1, paddingTop: 60, backgroundColor: '#F8F9FF' },
  titulo: { fontWeight: 'bold', color: '#333', paddingHorizontal: 24, marginBottom: 16 },
  conteudo: { paddingHorizontal: 24, paddingBottom: 40 },
  searchContainer: { marginBottom: 16 },
  searchInput: { backgroundColor: '#EAECEF', borderRadius: 28 },
  searchOutline: { borderRadius: 28, borderWidth: 0 },
  carregando: { marginTop: 32 },
  estado: { alignItems: 'center', marginTop: 32, gap: 12 },
  textoEstado: { textAlign: 'center', color: '#666', marginTop: 32 },
  tentar: { padding: 12 },
  tentarTexto: { color: '#3e5f90', fontWeight: 'bold', fontSize: 16 },
});
