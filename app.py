from flask import Flask, render_template, request, jsonify
import hashlib
import time
import json
import random
import sys
import requests
from urllib.parse import urlparse
from ecdsa import SigningKey, SECP256k1

app = Flask(__name__)

# ================= WALLET =================
def create_wallet():
    sk = SigningKey.generate(curve=SECP256k1)
    vk = sk.get_verifying_key()
    return sk.to_string().hex(), vk.to_string().hex()

def sign_transaction(private_key, data):
    sk = SigningKey.from_string(bytes.fromhex(private_key), curve=SECP256k1)
    return sk.sign(data.encode()).hex()

# ================= BLOCK =================
class Block:
    def __init__(self, index, transactions, prev_hash):
        self.index = index
        self.timestamp = time.time()
        self.transactions = transactions
        self.prev_hash = prev_hash
        self.nonce = 0
        self.hash = self.mine_block(3)

    def calculate_hash(self):
        text = str(self.index) + str(self.timestamp) + json.dumps(self.transactions) + self.prev_hash + str(self.nonce)
        return hashlib.sha256(text.encode()).hexdigest()

    def mine_block(self, difficulty):
        while True:
            h = self.calculate_hash()
            if h.startswith("0"*difficulty):
                return h
            self.nonce += 1

# ================= BLOCKCHAIN =================
class Blockchain:
    def __init__(self):
        self.chain = [self.create_genesis()]
        self.pending_transactions = []
        self.nodes = set()   # ✅ dùng set

    def create_genesis(self):
        return Block(0, [], "0")

    # ================= TRANSACTION =================
    def add_transaction(self, sender, receiver, amount, signature=None):
        tx = {
            "sender": sender,
            "receiver": receiver,
            "amount": amount,
            "signature": signature
        }
        self.pending_transactions.append(tx)
        self.broadcast_transaction(tx)

    def receive_transaction(self, tx):
        self.pending_transactions.append(tx)

    # ================= MINING =================
    def mine(self, miner):
        if not self.pending_transactions:
            return None

        # reward
        self.pending_transactions.append({
            "sender": "SYSTEM",
            "receiver": miner,
            "amount": 10
        })

        prev = self.chain[-1]
        block = Block(len(self.chain), self.pending_transactions, prev.hash)

        self.chain.append(block)
        self.pending_transactions = []
        return block

    # ================= VALIDATE =================
    def is_valid(self, chain=None):
        if chain is None:
            chain = self.chain

        for i in range(1, len(chain)):
            cur = chain[i]
            prev = chain[i-1]

            # nếu là dict (nhận từ node khác)
            if isinstance(cur, dict):
                if cur['prev_hash'] != prev['hash']:
                    return False
            else:
                if cur.hash != cur.calculate_hash():
                    return False
                if cur.prev_hash != prev.hash:
                    return False

        return True

    # ================= NODE =================
    def add_node(self, address):
        parsed = urlparse(address)
        self.nodes.add(parsed.netloc)

    def broadcast_transaction(self, tx):
        for node in self.nodes:
            try:
                requests.post(
                    f"http://{node}/receive_tx",
                    json=tx,   # ✅ FIX
                    timeout=2
                )
            except:
                pass

    # ================= CONSENSUS =================
    def replace_chain(self):
        longest_chain = None
        max_length = len(self.chain)

        for node in self.nodes:
            try:
                res = requests.get(f"http://{node}/get_chain", timeout=2)

                if res.status_code == 200:
                    data = res.json()
                    length = data['length']
                    chain = data['chain']

                    if length > max_length and self.is_valid(chain):
                        max_length = length
                        longest_chain = chain
            except:
                pass

        if longest_chain:
            self.chain = longest_chain
            return True

        return False


bc = Blockchain()

# ================= ROUTES =================
@app.route('/')
def home():
    return render_template("index.html")

@app.route('/wallet')
def wallet():
    return render_template("wallet.html")

@app.route('/help')
def help():
    return render_template("help.html")

# ================= API =================
@app.route('/chain')
def chain():
    return jsonify([b.__dict__ for b in bc.chain])

@app.route('/pending')
def pending():
    return jsonify(bc.pending_transactions)

@app.route('/add_transaction', methods=['POST'])
def add_tx():
    bc.add_transaction(
        request.form['sender'],
        request.form['receiver'],
        request.form['amount']
    )
    return "OK"

@app.route('/mine', methods=['POST'])
def mine():
    block = bc.mine(request.form['miner'])
    return "Mined" if block else "No TX"

@app.route('/check')
def check():
    return "✅ Hợp lệ" if bc.is_valid() else "❌ Bị hack"

@app.route('/hack')
def hack():
    if len(bc.chain) > 1:
        bc.chain[1].transactions = [{"sender":"HACK","receiver":"YOU","amount":9999}]
    return "OK"

# ================= NETWORK =================
@app.route('/add_node', methods=['POST'])
def add_node():
    bc.add_node(request.form['node'])
    return "OK"

@app.route('/nodes')
def nodes():
    return jsonify(bc.nodes)

@app.route('/receive_tx', methods=['POST'])
def receive_tx():
    bc.pending_transactions.append(request.form.to_dict())
    return "OK"

# ================= WALLET =================
@app.route('/create_wallet')
def new_wallet():
    pri, pub = create_wallet()
    return jsonify({"private":pri, "public":pub})

@app.route('/sign', methods=['POST'])
def sign():
    sig = sign_transaction(request.form['private'], request.form['data'])
    return sig

@app.route('/get_chain', methods=['GET'])
def get_chain():
    chain_data = []

    for block in bc.chain:
        chain_data.append({
            "index": block.index,
            "transactions": block.transactions,
            "hash": block.hash,
            "prev_hash": block.prev_hash
        })

    return jsonify({
        "chain": chain_data,
        "length": len(chain_data)
    })
@app.route('/connect_node', methods=['POST'])
def connect_node():
    nodes = request.get_json().get('nodes')

    for node in nodes:
        bc.add_node(node)

    return jsonify({"msg": "Connected nodes"})
@app.route('/sync', methods=['GET'])
def sync():
    replaced = bc.replace_chain()

    if replaced:
        return jsonify({"msg": "Chain updated"})
    else:
        return jsonify({"msg": "Already latest"})
# ================= RUN =================
if __name__ == "__main__":
    port = 5000
    if len(sys.argv) > 1:
        port = int(sys.argv[1])

    app.run(port=port, debug=True)