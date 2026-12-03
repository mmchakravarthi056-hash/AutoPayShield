// Analytics charts are built from category and service summaries in the database.
if (window.Chart && window.analyticsData) {
  const palette=['#315EFB','#7957E8','#16A34A','#F59E0B','#EC4899','#06B6D4','#F97316'];
  const service=document.getElementById('serviceChart'); const rows=Object.entries(window.analyticsData.service||{});
  if(service) new Chart(service,{type:'bar',data:{labels:rows.map(r=>r[0]),datasets:[{label:'Monthly equivalent (₹)',data:rows.map(r=>r[1]),backgroundColor:palette,borderRadius:7}]},options:{indexAxis:'y',responsive:true,maintainAspectRatio:false,plugins:{legend:{display:false}},scales:{x:{beginAtZero:true,grid:{color:'#edf0f5'}},y:{grid:{display:false}}}}});
  const category=document.getElementById('analyticsCategoryChart'); const cats=Object.entries(window.analyticsData.category||{});
  if(category) new Chart(category,{type:'doughnut',data:{labels:cats.map(r=>r[0]),datasets:[{data:cats.map(r=>r[1]),backgroundColor:palette,borderWidth:0}]},options:{responsive:true,maintainAspectRatio:false,plugins:{legend:{position:'bottom',labels:{usePointStyle:true,padding:18}}},cutout:'68%'}});
}
