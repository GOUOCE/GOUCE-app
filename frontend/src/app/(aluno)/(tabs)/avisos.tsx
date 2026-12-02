import React, { useState } from 'react';
import { ActivityIndicator, RefreshControl, ScrollView, StyleSheet, TouchableOpacity, View } from 'react-native';
import { Text } from 'react-native-paper';
import { useFocusEffect } from 'expo-router';

import { avisoService, AvisoItem } from '@/services/avisoService';
import { CardAviso } from '@/components/avisos/CardAviso';
import { getErrorMessage } from '@/utils/errorUtils';

export default function MuralAvisosAlunoScreen() {
  const [avisos, setAvisos] = useState<AvisoItem[]>([]);
  const [carregando, setCarregando] = useState(true);
  const [atualizando, setAtualizando] = useState(false);
  const [erro, setErro] = useState<string | null>(null);

  const carregar = React.useCallback(async (puxou = false) => {
    if (puxou) setAtualizando(true);
    try {
      setAvisos(await avisoService.listarAvisos());
      setErro(null);
    } catch (e) {
      setErro(getErrorMessage(e, 'Não foi possível carregar os avisos.'));
    } finally {
      setCarregando(false);
      setAtualizando(false);
    }
  }, []);

  // Ao abrir a aba, sempre busca de novo: avisos publicados, editados ou inativados aparecem na hora.
  useFocusEffect(
    React.useCallback(() => {
      carregar();
    }, [carregar]),
  );

  return (
    <View style={styles.container}>
      <Text variant="headlineSmall" style={styles.titulo}>
        Mural de Avisos
      </Text>

      <ScrollView
        contentContainerStyle={styles.conteudo}
        showsVerticalScrollIndicator={false}
        refreshControl={<RefreshControl refreshing={atualizando} onRefresh={() => carregar(true)} />}
      >
        {carregando && <ActivityIndicator style={styles.carregando} color="#3e5f90" />}

        {!carregando && erro && (
          <View style={styles.estado} testID="mural-erro">
            <Text style={styles.textoEstado}>{erro}</Text>
            <TouchableOpacity onPress={() => carregar()} style={styles.tentar} testID="mural-tentar-novamente">
              <Text style={styles.tentarTexto}>Tentar novamente</Text>
            </TouchableOpacity>
          </View>
        )}

        {!carregando && !erro && avisos.length === 0 && (
          <Text style={styles.textoEstado} testID="mural-vazio">
            Não há avisos no momento.
          </Text>
        )}

        {!erro && avisos.map((aviso) => <CardAviso key={aviso.id} aviso={aviso} />)}
      </ScrollView>
    </View>
  );
}

const styles = StyleSheet.create({
  container: { flex: 1, paddingTop: 60, backgroundColor: '#F8F9FF' },
  titulo: { fontWeight: 'bold', color: '#333', paddingHorizontal: 24, marginBottom: 16 },
  conteudo: { paddingHorizontal: 24, paddingBottom: 40 },
  carregando: { marginTop: 32 },
  estado: { alignItems: 'center', marginTop: 32, gap: 12 },
  textoEstado: { textAlign: 'center', color: '#666', marginTop: 32 },
  tentar: { padding: 12 },
  tentarTexto: { color: '#3e5f90', fontWeight: 'bold', fontSize: 16 },
});
