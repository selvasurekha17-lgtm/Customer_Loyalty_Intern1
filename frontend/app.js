let tierChart,segmentChart;
const fmt=n=>Number(n||0).toLocaleString("en-IN");
async function api(url,opts){const r=await fetch(url,opts);const d=await r.json();if(!r.ok)throw new Error(d.detail||"Request failed");return d}
async function loadDashboard(){const d=await api("/api/dashboard");document.getElementById("total").textContent=fmt(d.total_members);document.getElementById("active").textContent=fmt(d.active_members);document.getElementById("points").textContent=fmt(d.points_liability);document.getElementById("ltv").textContent="₹"+fmt(Math.round(d.avg_ltv));document.getElementById("repeat").textContent=(d.repeat_purchase_rate*100).toFixed(1)+"%";document.getElementById("redemption").textContent=(d.redemption_engagement*100).toFixed(1)+"%";document.getElementById("roi").textContent=d.program_roi.toFixed(2)+"×";
if(tierChart)tierChart.destroy();tierChart=new Chart(document.getElementById("tierChart"),{type:"doughnut",data:{labels:d.tiers.map(x=>x.tier),datasets:[{data:d.tiers.map(x=>x.count),backgroundColor:["#c18b61","#aeb8c8","#e5bd55","#9293e5","#49bfc2"],borderWidth:0}]},options:{plugins:{legend:{position:"bottom",labels:{boxWidth:9,font:{size:10}}}}}});
if(segmentChart)segmentChart.destroy();segmentChart=new Chart(document.getElementById("segmentChart"),{type:"bar",data:{labels:d.segments.map(x=>x.segment),datasets:[{data:d.segments.map(x=>x.count),backgroundColor:"#7667e9",borderRadius:5}]},options:{plugins:{legend:{display:false}},scales:{x:{ticks:{font:{size:9}},grid:{display:false}},y:{grid:{color:"#f0f1f5"}}}}});}
async function loadMembers(){try{const q=document.getElementById("search").value,s=document.getElementById("segmentFilter").value;const rows=await api(`/api/members?search=${encodeURIComponent(q)}&segment=${encodeURIComponent(s)}`);document.getElementById("memberRows").innerHTML=rows.map(m=>`<tr><td><span class="member-name">${m.name}</span><br><small>${m.member_id} · ${m.city}</small></td><td>${m.tier}</td><td><span class="tag">${m.segment}</span></td><td>${fmt(m.points)}</td><td>₹${fmt(Math.round(m.lifetime_value))}</td><td><button class="primary" onclick="selectMember('${m.member_id}')">View</button></td></tr>`).join("")}catch(e){console.error(e)}}async function selectMember(id) {
    document.getElementById("purchaseMember").value = id;
    document.getElementById("offerMember").value = id;

    const section = document.getElementById("memberProfile");
    section.style.display = "block";

    try {
        const m = await api("/api/members/" + encodeURIComponent(id));

        document.getElementById("profileName").textContent = m.name;
        document.getElementById("profileId").textContent = m.member_id;
        document.getElementById("profileCity").textContent = m.city;
        document.getElementById("profileEmail").textContent = m.email;
        document.getElementById("profileTier").textContent = m.tier;
        document.getElementById("profileSegment").textContent = m.segment;
        document.getElementById("profilePoints").textContent = fmt(m.points);
        document.getElementById("profileLTV").textContent =
            "₹" + fmt(Math.round(m.lifetime_value));
        document.getElementById("profileCategory").textContent =
            m.preferred_category;
        document.getElementById("profileJoined").textContent =
            "Joined: " + m.joined_at;

        document.getElementById("profileTransactions").innerHTML =
            m.recent_transactions.map(t =>
                `<p>${t.created_at.slice(0,10)} · ${t.category} · ₹${fmt(t.amount)} · ${t.channel}</p>`
            ).join("") || "No purchases found.";

        document.getElementById("profileLedger").innerHTML =
            m.recent_ledger.map(l =>
                `<p>${l.created_at.slice(0,10)} · ${l.event_type} · ${l.points > 0 ? "+" : ""}${fmt(l.points)} points · ${l.description}</p>`
            ).join("") || "No points history found.";

        section.scrollIntoView({ behavior: "smooth" });

    } catch (error) {
        alert("Could not load member profile: " + error.message);
    }
}

function closeMemberProfile() {
    document.getElementById("memberProfile").style.display = "none";
    document.getElementById("members").scrollIntoView({
        behavior: "smooth"
    });
}
async function loadRewards(){const rows=await api("/api/rewards");document.getElementById("rewardGrid").innerHTML=rows.map((r,i)=>`<div class="reward"><div class="emoji">${["🎁","🚚","👗","💄","💸","🎬","🌿","⭐"][i%8]}</div><b>${r.name}</b><small>${r.category} · ${r.stock} in stock</small><strong>${fmt(r.points_cost)} points</strong></div>`).join("")}
async function loadSegments(){const rows=await api("/api/segments");document.getElementById("segmentGrid").innerHTML=rows.map(s=>`<div class="segment-card"><b>${s.segment}</b><strong>${fmt(s.members)}</strong><small>Members · Avg LTV ₹${fmt(Math.round(s.avg_ltv))}<br>Avg points ${fmt(s.avg_points)}</small></div>`).join("")}
async function simulatePurchase(){const box=document.getElementById("purchaseResult");box.textContent="Processing purchase…";try{const d=await api("/api/purchase",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({member_id:document.getElementById("purchaseMember").value,amount:Number(document.getElementById("purchaseAmount").value),category:document.getElementById("purchaseCategory").value,channel:document.getElementById("purchaseChannel").value})});box.textContent=`✓ ${d.message}. Earned ${fmt(d.points_earned)} points · New balance ${fmt(d.new_balance)} · ${d.tier} tier`;const rows=await api("/api/ledger/"+document.getElementById("purchaseMember").value);document.getElementById("ledgerRows").innerHTML=rows.map(x=>`${x.created_at.slice(0,10)} · ${x.event_type} · ${x.points>0?"+":""}${fmt(x.points)} points · ${x.description}`).join("<br>");await loadDashboard();}catch(e){box.textContent="⚠ "+e.message}}
async function generateOffer(){const el=document.getElementById("offerResult");el.textContent="Generating…";try{const d=await api("/api/genai/offer/"+document.getElementById("offerMember").value);el.textContent=d.content||`Subject: ${d.subject}\n\n${d.body}\n\nCTA: ${d.cta}\n\nSource: ${d.source}`}catch(e){el.textContent="Could not generate offer: "+e.message}}
async function loadAll(){try{await Promise.all([loadDashboard(),loadMembers(),loadRewards(),loadSegments()])}catch(e){console.error(e)}}loadAll();

async function loadLedger() {
    const memberId = document.getElementById("ledgerMember").value.trim();
    const history = document.getElementById("ledgerHistory");

    if (!memberId) {
        history.textContent = "Please enter a Member ID.";
        return;
    }

    history.textContent = "Loading points history...";

    try {
        const rows = await api("/api/ledger/" + encodeURIComponent(memberId));

        if (!rows.length) {
            history.textContent = "No points history found.";
            return;
        }

        history.innerHTML = rows.map(item => `
            <p>
                <strong>${item.event_type}</strong> ·
                ${item.points > 0 ? "+" : ""}${fmt(item.points)} points
                <br>
                ${item.description}
                <br>
                <small>${item.created_at.slice(0, 10)}</small>
            </p>
        `).join("");

    } catch (error) {
        history.textContent = "Error: " + error.message;
    }
}