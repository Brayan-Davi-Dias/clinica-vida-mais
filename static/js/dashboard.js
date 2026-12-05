// Painel — carrega métricas da API
document.addEventListener('DOMContentLoaded', async () => {
  const el = document.getElementById('metricas');
  if (!el) return;
  try {
    const res = await fetch('/api/dashboard/resumo');
    const data = await res.json();
    const m = data.metricas || {};
    el.innerHTML = `
      <div class="metrica"><b>${m.consultas_hoje ?? 0}</b>Consultas hoje</div>
      <div class="metrica"><b>${m.total_pacientes ?? 0}</b>Pacientes</div>
      <div class="metrica"><b>${m.total_medicos ?? 0}</b>Médicos</div>
      <div class="metrica"><b>${m.consultas_mes ?? 0}</b>Consultas no mês</div>
      <div class="metrica"><b>R$ ${(m.receita_mes ?? 0).toFixed(2)}</b>Receita do mês</div>
      <div class="metrica"><b>${m.consultas_pendentes ?? 0}</b>Aguardando confirmação</div>`;
  } catch (e) { el.innerHTML = '<p class="erro">Não foi possível carregar as métricas.</p>'; }
});
