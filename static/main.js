// ================= SEND TRANSACTION =================
function sendTx(){
 let s = sender.value.trim();
 let r = receiver.value.trim();
 let a = amount.value.trim();

 if(!s || !r || !a){
    alert("⚠️ Nhập đầy đủ thông tin!");
    return;
 }

 fetch('/add_transaction',{
   method:'POST',
   headers:{'Content-Type':'application/x-www-form-urlencoded'},
   body:`sender=${s}&receiver=${r}&amount=${a}`
 })
 .then(()=>{
    sender.value="";
    receiver.value="";
    amount.value="";
    showStatus("✅ Gửi giao dịch thành công");
    loadPending();
 });
}
// Hàm hiển thị Pending đẹp hơn
function loadPending() {
    fetch('/pending')
    .then(r => r.json())
    .then(data => {
        let div = document.getElementById("pending");
        if(data.length === 0) {
            div.innerHTML = `<p style="color: #64748b;">Chưa có giao dịch nào đang chờ...</p>`;
            return;
        }
        div.innerHTML = data.map(t => `
            <div class="pending-item">
                <span><b>${t.sender}</b> → <b>${t.receiver}</b></span>
                <span style="color: #38bdf8; font-weight: bold;">${t.amount} BTC</span>
            </div>
        `).join("");
    });
}
// ================= LOAD PENDING =================
function loadPending(){
 fetch('/pending')
 .then(r=>r.json())
 .then(data=>{
    let div=document.getElementById("pending");

    if(data.length === 0){
        div.innerHTML="<i>Không có giao dịch chờ</i>";
        return;
    }

    div.innerHTML="<h4>📥 Pending:</h4>";
    data.forEach(t=>{
        div.innerHTML+=`
        <div class="card">
            💸 ${t.sender} → ${t.receiver} : <b>${t.amount}</b>
        </div>`;
    });
 });
}

// ================= LOAD CHAIN =================
function load(){
 fetch('/chain')
 .then(r=>r.json())
 .then(data=>{
    let div=document.getElementById("chain");
    div.innerHTML="";

    data.forEach(b=>{
        let txHtml = "";

        if(b.transactions){
            b.transactions.forEach(t=>{
                txHtml += `<div>• ${t.sender} → ${t.receiver}: ${t.amount}</div>`;
            });
        }

        div.innerHTML+=`
        <div class="card">
            <b>📦 Block ${b.index}</b><br>
            ⏱ ${b.timestamp}<br><br>

            <b>Transactions:</b><br>
            ${txHtml || "Không có"}

            <br><br>
            🔗 Hash: ${b.hash.substring(0,20)}...<br>
            ⛓ Prev: ${b.prev_hash.substring(0,20)}...
        </div>`;
    });
 });
}

// ================= MINE =================
function mine(){
 let m = miner.value.trim();

 if(!m){
    alert("⚠️ Nhập địa chỉ miner!");
    return;
 }

 showStatus("⛏️ Đang đào block...");

 fetch('/mine',{
   method:'POST',
   headers:{'Content-Type':'application/x-www-form-urlencoded'},
   body:'miner='+m
 })
 .then(res=>res.text())
 .then(msg=>{
    showStatus("✅ " + msg);
    load();
    loadPending();
 });
}

// ================= CHECK =================
function check(){
 fetch('/check')
 .then(r=>r.text())
 .then(t=>showStatus(t));
}

// ================= HACK =================
function hack(){
 fetch('/hack')
 .then(()=>{
    showStatus("⚠️ Blockchain đã bị hack!");
    load();
 });
}

// ================= NODE =================
function addNode(){
 let n = node.value.trim();

 if(!n){
    alert("Nhập node!");
    return;
 }

 fetch('/add_node',{
   method:'POST',
   headers:{'Content-Type':'application/x-www-form-urlencoded'},
   body:'node='+n
 })
 .then(()=>{
    node.value="";
    showStatus("🌐 Đã thêm node");
    loadNodes();
 });
}

function loadNodes(){
 fetch('/nodes')
 .then(r=>r.json())
 .then(data=>{
    let div=document.getElementById("nodes");
    div.innerHTML="";

    data.forEach(n=>{
        div.innerHTML+=`<div class="node">🟢 ${n}</div>`;
    });
 });
}

// ================= STATUS =================
function showStatus(msg){
 document.getElementById("status").innerText = msg;
}

// ================= AUTO REFRESH =================
setInterval(()=>{
 loadPending();
 loadNodes();
}, 5000);

// ================= INIT =================
load();
loadPending();
loadNodes();