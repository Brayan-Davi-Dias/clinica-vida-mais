// Demo estática Clínica Vida+ — dados fictícios, sem backend.
const medicos = [
  {nome: 'Dra. Sofia Mendes', esp: 'Clínica Geral', crm: 'CRM-SP 123456'},
  {nome: 'Dr. Carlos Lima', esp: 'Cardiologia', crm: 'CRM-SP 234567'},
  {nome: 'Dra. Juliana Rocha', esp: 'Pediatria', crm: 'CRM-SP 345678'},
  {nome: 'Dr. Rafael Torres', esp: 'Ortopedia', crm: 'CRM-SP 456789'},
  {nome: 'Dra. Beatriz Almeida', esp: 'Dermatologia', crm: 'CRM-SP 567890'},
];
const pacientes = [
  {nome: 'Maria Silva', convenio: 'Unimed', tel: '(11) 98801-1001'},
  {nome: 'João Pereira', convenio: 'Particular', tel: '(11) 98801-1002'},
  {nome: 'Ana Costa', convenio: 'Amil', tel: '(11) 98801-1003'},
  {nome: 'Pedro Santos', convenio: 'Particular', tel: '(11) 98801-1004'},
  {nome: 'Lucia Ferreira', convenio: 'SulAmérica', tel: '(11) 98801-1005'},
  {nome: 'Gabriel Oliveira', convenio: 'Unimed', tel: '(11) 98801-1006'},
];
const consultas = [
  {hora: '09:00', paciente: 'Maria Silva', medico: 'Dra. Sofia Mendes', esp: 'Clínica Geral', status: 'confirmada'},
  {hora: '10:30', paciente: 'João Pereira', medico: 'Dr. Carlos Lima', esp: 'Cardiologia', status: 'agendada'},
  {hora: '11:00', paciente: 'Gabriel Oliveira', medico: 'Dra. Sofia Mendes', esp: 'Clínica Geral', status: 'realizada'},
  {hora: '14:00', paciente: 'Ana Costa', medico: 'Dra. Juliana Rocha', esp: 'Pediatria', status: 'agendada'},
  {hora: '15:30', paciente: 'Pedro Santos', medico: 'Dr. Rafael Torres', esp: 'Ortopedia', status: 'confirmada'},
  {hora: '16:00', paciente: 'Lucia Ferreira', medico: 'Dra. Beatriz Almeida', esp: 'Dermatologia', status: 'agendada'},
];
function tabela(linhas, cols) {
  return '<div class="tabela"><table><tr>' + cols.map(c => '<th>' + c + '</th>').join('') + '</tr>' +
    linhas.map(l => '<tr>' + l.map(v => '<td>' + v + '</td>').join('') + '</tr>').join('') + '</table></div>';
}
document.querySelectorAll('[data-perfil]').forEach(b => b.addEventListener('click', () => {
  document.getElementById('tela-login').style.display = 'none';
  document.getElementById('tela-app').style.display = 'block';
  document.getElementById('menu').style.display = 'block';
  document.getElementById('boas-vindas').textContent = 'Olá, ' + b.dataset.perfil;
  document.getElementById('metricas').innerHTML =
    '<div class="metrica"><b>6</b>Consultas hoje</div><div class="metrica"><b>6</b>Pacientes</div>' +
    '<div class="metrica"><b>5</b>Médicos</div><div class="metrica"><b>R$ 1.000,00</b>Receita do mês</div>';
  document.getElementById('proximas').innerHTML = tabela(consultas.slice(0, 4).map(c => [c.hora, c.paciente, c.medico, '<span class="tag">' + c.status + '</span>']), ['Hora', 'Paciente', 'Médico', 'Status']);
  document.getElementById('agenda').innerHTML = tabela(consultas.map(c => [c.hora, c.paciente, c.medico, c.esp, '<span class="tag">' + c.status + '</span>']), ['Hora', 'Paciente', 'Médico', 'Especialidade', 'Status']);
  document.getElementById('lista-pacientes').innerHTML = tabela(pacientes.map(p => [p.nome, p.convenio, p.tel]), ['Nome', 'Convênio', 'Telefone']);
  document.getElementById('lista-consultas').innerHTML = tabela(consultas.map(c => [c.hora, c.paciente, c.medico, '<span class="tag">' + c.status + '</span>']), ['Hora', 'Paciente', 'Médico', 'Status']);
  document.getElementById('lista-medicos').innerHTML = tabela(medicos.map(m => [m.nome, m.esp, m.crm]), ['Nome', 'Especialidade', 'CRM']);
}));
document.querySelectorAll('#menu button[data-aba]').forEach(b => b.addEventListener('click', () => {
  document.querySelectorAll('#menu button[data-aba]').forEach(x => x.classList.remove('ativo'));
  b.classList.add('ativo');
  ['painel', 'agenda', 'pacientes', 'consultas', 'medicos'].forEach(a => {
    document.getElementById('aba-' + a).style.display = a === b.dataset.aba ? 'block' : 'none';
  });
}));
document.getElementById('btn-sair').addEventListener('click', () => location.reload());
