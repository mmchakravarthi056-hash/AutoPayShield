// Dashboard charts use figures supplied by the SQLite-backed Flask route.
if (window.Chart && window.dashboardData) {
  const colors = ['#315EFB','#7957E8','#16A34A','#F59E0B','#EC4899','#06B6D4','#F97316'];
  const spending = document.getElementById('spendingChart');
  if (spending) new Chart(spending, {type:'line',data:{labels:['Monthly estimate'],datasets:[{data:[window.dashboardData.monthly],borderColor:'#315EFB',backgroundColor:'rgba(49,94,251,.12)',fill:true,tension:.35,pointRadius:5}]},options:{responsive:true,maintainAspectRatio:false,plugins:{legend:{display:false}},scales:{y:{beginAtZero:true,grid:{color:'#edf0f5'}},x:{grid:{display:false}}}}});
  const category = document.getElementById('categoryChart');
  const entries = Object.entries(window.dashboardData.categories || {});
  if (category) new Chart(category, {type:'doughnut',data:{labels:entries.map(x=>x[0]),datasets:[{data:entries.map(x=>x[1]),backgroundColor:colors,borderWidth:0}]},options:{responsive:true,maintainAspectRatio:false,plugins:{legend:{position:'bottom',labels:{usePointStyle:true,padding:18}}},cutout:'68%'}});
}
