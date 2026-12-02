import React, { useEffect, useRef, useState } from 'react';
import { ActivityIndicator, FlatList, StyleSheet, TouchableOpacity, View } from 'react-native';
import { Text, TextInput } from 'react-native-paper';
import { useFocusEffect, useRouter } from 'expo-router';
import { ChevronLeft, Plus, Search, X } from 'lucide-react-native';

import { avisoService, AvisoItem } from '@/services/avisoService';
import { CardAviso } from '@/components/avisos/CardAviso';
import { AppPopup, PopupType } from '@/components/ui/AppPopup';
import { getErrorMessage } from '@/utils/errorUtils';

const ATRASO_BUSCA_MS = 350;

export default function MuralAvisosAdminScreen() {
  const router = useRouter();

  const [busca, setBusca] = useState('');
  const [buscaAplicada, setBuscaAplicada] = useState('');
  const [avisos, setAvisos] = useState<AvisoItem[]>([]);
  const [carregando, setCarregando] = useState(false);
  const [falhou, setFalhou] = useState(false);
  const ultimaRequisicao = useRef(0);

  const [popup, setPopup] = useState<{
    visible: boolean;
    type?: PopupType;
    title: string;
    message: string;
    confirmText?: string;
    cancelText?: string;
    confirmColor?: string;
    onConfirm?: () => void;
  }>({ visible: false, title: '', message: '' });

  const showPopup = React.useCallback(
    (config: Omit<typeof popup, 'visible'>) => setPopup({ ...config, visible: true }),
    [],
  );
  const closePopup = () => setPopup((prev) => ({ ...prev, visible: false }));

  // A busca só vai para a API depois que a pessoa para de digitar.
  useEffect(() => {
    const espera = setTimeout(() => setBuscaAplicada(busca.trim()), ATRASO_BUSCA_MS);
    return () => clearTimeout(espera);
  }, [busca]);

  const carregar = React.useCallback(async () => {
    const numero = ++ultimaRequisicao.current;
    setCarregando(true);
    try {
      const lista = await avisoService.listarAvisos(buscaAplicada);
      if (numero !== ultimaRequisicao.current) return; // resposta de uma busca antiga
      setAvisos(lista);
      setFalhou(false);
    } catch (erro) {
      if (numero !== ultimaRequisicao.current) return;
      setFalhou(true);
      showPopup({
        type: 'error',
        title: 'Erro de Conexão',
        message: getErrorMessage(erro, 'Não foi possível carregar os avisos.'),
        confirmText: 'Entendido',
      });
    } finally {
      if (numero === ultimaRequisicao.current) setCarregando(false);
    }
  }, [buscaAplicada, showPopup]);

  useFocusEffect(
    React.useCallback(() => {
      carregar();
    }, [carregar]),
  );

  const voltar = () => {
    if (router.canGoBack()) router.back();
    else router.replace('/(administrador)/home' as any);
  };

  const novoAviso = () => router.push('/(administrador)/avisos/formulario' as any);

  const editar = (aviso: AvisoItem) =>
    router.push({
      pathname: '/(administrador)/avisos/formulario',
      params: { id: String(aviso.id) },
    } as any);

  const inativar = (aviso: AvisoItem) => {
    showPopup({
      type: 'warning',
      title: 'Inativar aviso?',
      message: `O aviso "${aviso.titulo}" deixará de ser exibido no mural dos alunos.`,
      confirmText: 'Inativar',
      cancelText: 'Cancelar',
      confirmColor: '#B00020',
      onConfirm: async () => {
        closePopup();
        try {
          await avisoService.inativarAviso(aviso.id);
          carregar();
          showPopup({
            type: 'success',
            title: 'Mural de Avisos',
            message: 'Aviso inativado com sucesso',
            confirmText: 'OK',
            onConfirm: closePopup,
          });
        } catch (erro: any) {
          showPopup({
            type: 'error',
            title: erro?.response ? 'Não foi possível inativar' : 'Erro de Conexão',
            message: getErrorMessage(erro, 'Não foi possível inativar o aviso.'),
            confirmText: 'Entendido',
          });
          carregar();
        }
      },
    });
  };

  return (
    <View style={styles.container}>
      <View style={styles.header}>
        <TouchableOpacity onPress={voltar} accessibilityLabel="Voltar" testID="avisos-voltar">
          <ChevronLeft size={32} color="#333" />
        </TouchableOpacity>
        <Text variant="headlineSmall" style={styles.headerTitle}>
          Mural de Avisos
        </Text>
        <TouchableOpacity style={styles.novoButton} onPress={novoAviso} testID="avisos-novo">
          <Plus size={20} color="#3e5f90" />
          <Text style={styles.novoText}>Novo Aviso</Text>
        </TouchableOpacity>
      </View>

      <AppPopup
        visible={popup.visible}
        type={popup.type}
        title={popup.title}
        message={popup.message}
        confirmText={popup.confirmText}
        cancelText={popup.cancelText}
        confirmColor={popup.confirmColor}
        onConfirm={popup.onConfirm}
        onDismiss={closePopup}
      />

      <FlatList
        data={avisos}
        keyExtractor={(aviso) => String(aviso.id)}
        renderItem={({ item }) => <CardAviso aviso={item} onEditar={editar} onInativar={inativar} />}
        ListHeaderComponent={
          <View style={styles.searchContainer}>
            <TextInput
              placeholder="Buscar por título"
              value={busca}
              onChangeText={setBusca}
              mode="outlined"
              dense
              outlineStyle={styles.searchOutline}
              left={<TextInput.Icon icon={() => <Search size={20} color="#666" />} />}
              right={
                busca ? (
                  <TextInput.Icon icon={() => <X size={18} color="#666" />} onPress={() => setBusca('')} />
                ) : undefined
              }
              style={styles.searchInput}
            />
          </View>
        }
        ListEmptyComponent={
          carregando ? (
            <ActivityIndicator style={styles.carregando} color="#3e5f90" />
          ) : falhou ? (
            <TouchableOpacity onPress={carregar} style={styles.tentarNovamente} testID="avisos-tentar-novamente">
              <Text style={styles.novoText}>Tentar novamente</Text>
            </TouchableOpacity>
          ) : (
            <Text style={styles.emptyText} testID="avisos-vazio">
              {buscaAplicada ? 'Nenhum aviso encontrado para a busca.' : 'Nenhum aviso publicado.'}
            </Text>
          )
        }
        contentContainerStyle={styles.scrollContent}
        showsVerticalScrollIndicator={false}
        keyboardShouldPersistTaps="handled"
      />
    </View>
  );
}

const styles = StyleSheet.create({
  container: { flex: 1, paddingTop: 60, backgroundColor: '#F8F9FF' },
  header: {
    flexDirection: 'row',
    alignItems: 'center',
    paddingHorizontal: 20,
    marginBottom: 24,
    gap: 12,
  },
  headerTitle: { fontWeight: 'bold', color: '#333', flex: 1 },
  novoButton: { flexDirection: 'row', alignItems: 'center', gap: 4 },
  novoText: { color: '#3e5f90', fontWeight: 'bold', fontSize: 16 },
  scrollContent: { paddingHorizontal: 24, paddingBottom: 40 },
  searchContainer: { marginBottom: 16 },
  searchInput: { backgroundColor: '#EAECEF', borderRadius: 28 },
  searchOutline: { borderRadius: 28, borderWidth: 0 },
  carregando: { marginTop: 24 },
  emptyText: { textAlign: 'center', color: '#666', marginTop: 32 },
  tentarNovamente: { alignItems: 'center', marginTop: 24, padding: 12 },
});
