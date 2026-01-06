from struct import pack
from struct import pack
from bech32 import bech32
from random import randrange
from secp256k1 import secp256k1
import hashlib

txid = "8a081631c920636ed71f9de5ca24cb9da316c2653f4dc87c9a1616451c53748e"
vout = 1
value = 161000000

priv = 0x93485BBE0F0B2810937FC90E8145B2352B233FBD3DD7167525401DD30738503E
compressed_pub = bytes.fromhex(
    "038cd0455a2719bf72dc1414ef8f1675cd09dfd24442cb32ae6e8c8bbf18aaf5af"
)
pubkey_hash = "b234aee5ee74d7615c075b4fe81fd8ace54137f2"
addr = "bc1qkg62ae0wwntkzhq8td87s87c4nj5zdlj2ga8j7"

scriptcode = "1976a914" + pubkey_hash + "88ac"


class Outpoint:
    def __init__(self, txid: bytes, index: int):
        assert isinstance(txid, bytes)
        assert len(txid) == 32
        assert isinstance(index, int)
        self.txid = txid
        self.index = index

    def serialize(self):
        r = b""
        r += self.txid
        r += pack("<I", self.index)
        return r


class Input:
    def __init__(self):
        self.outpoint = None
        self.script = b""
        self.sequence = 0xFFFFFFFF
        self.value = 0
        self.scriptcode = b""

    @classmethod
    def from_output(cls, txid: str, vout: int, value: int, scriptcode: bytes):
        self = cls()
        self.outpoint = Outpoint(bytes.fromhex(txid)[::-1], vout)
        self.value = value
        self.scriptcode = bytes.fromhex(scriptcode)
        return self

    def serialize(self):
        r = b""
        r += self.outpoint.serialize()
        r += pack("<B", len(self.script))
        r += pack("<I", self.sequence)
        return r


# Use the bech32 library to find the version and data components from the address
# See the library source code for the exact definition
# https://github.com/saving-satoshi/bech32py/blob/main/bech32py/bech32.py


class Output:
    def __init__(self):
        self.value = 0
        self.witness_version = 0
        self.witness_data = b""

    @classmethod
    def from_options(cls, addr: str, value: int):
        assert isinstance(value, int)
        self = cls()

        self.value = value
        version, program = bech32.decode("bc", addr)
        self.witness_version = version
        self.witness_data = bytes(program)

        return self

    def serialize(self):
        r = bytes()
        r += pack("<Q", self.value)
        witness_data_len = len(self.witness_data)

        if self.witness_version == 0:
            op_version = 0x00
        else:
            op_version = 0x50

        script_pubkey = bytes([op_version, witness_data_len]) + self.witness_data
        script_pubkey_len = len(script_pubkey)

        r += bytes([script_pubkey_len]) + script_pubkey

        return r


class Witness:
    def __init__(self):
        self.items = []

    def push_item(self, data):
        self.items.append(data)

    def serialize(self):
        r = b""
        r += pack("<B", len(self.items))
        for item in self.items:
            r += pack("<B", len(item))
            r += item
        return r


class Transaction:
    def __init__(self):
        self.version = 2
        self.flags = bytes.fromhex("0001")
        self.inputs = []
        self.outputs = []
        self.witnesses = []
        self.locktime = 0

    def double_sha256(self, bytes):
        return hashlib.sha256(hashlib.sha256(bytes).digest()).digest()

    def digest(self, input_index: int, sighash_type: int = 1):
        # Start with an empty bytes object
        main_bytes = bytearray()

        # Append the transaction version in little endian
        main_bytes += pack("<I", self.version)

        # Create a temporary bytes object and write the serialized outpoints of every input
        temp_outpoints_bytes = bytearray()
        temp_sequences_bytes = bytearray()

        for i in range(len(self.inputs)):
            # Create a temporary bytes object and write the serialized outpoints of every input
            temp_outpoints_bytes.extend(self.inputs[i].outpoint.serialize())

            # Create a temporary bytes object and write the sequences of every input in little endian
            temp_sequences_bytes.extend(pack("<I", self.inputs[i].sequence))

        # double-SHA256 the serialized outpoints and append that to the main buffer
        temp_outpoints_double_sha256 = self.double_sha256(temp_outpoints_bytes)
        main_bytes.extend(temp_outpoints_double_sha256)

        # double-SHA256 the serialized sequences and append that to the main buffer
        temp_sequences_double_sha256 = self.double_sha256(temp_sequences_bytes)
        main_bytes.extend(temp_sequences_double_sha256)

        indexed_input = self.inputs[input_index]

        # Serialize the outpoint of the one input we are going to sign and add it to the main buffer
        main_bytes.extend(indexed_input.outpoint.serialize())

        # Serialize the scriptcode of the one input we are going to sign and add it to the main buffer
        main_bytes.extend(indexed_input.scriptcode)

        # Append the value of the input we are going to spend in little endian to the main buffer
        main_bytes.extend(pack("<Q", indexed_input.value))

        # Append the sequence of the input we are going to spend in little endian to the main buffer
        main_bytes.extend(pack("<I", indexed_input.sequence))

        temp_outputs_bytes = bytearray()

        for i in range(len(self.outputs)):
            # Create a temporary bytes object and write all the serialized outputs of this transaction
            temp_outputs_bytes.extend(self.outputs[i].serialize())

        # double-SHA256 the serialized outputs and append that to the main buffer
        temp_outputs_double_sha256 = self.double_sha256(temp_outputs_bytes)
        main_bytes.extend(temp_outputs_double_sha256)

        # Append the transaction locktime in little endian to the main buffer
        main_bytes.extend(pack("<I", self.locktime))

        # Append the sighash flags in little endian to the main buffer
        main_bytes.extend(pack("<I", sighash_type))
        # Finally, return the double-SHA256 of the entire main buffer
        main_bytes_double_sha256 = self.double_sha256(main_bytes)

        return main_bytes_double_sha256

    def compute_input_signature(self, index: int, key: int):
        # The math:
        #   k = random integer in [1, n-1]
        #   R = G * k
        #   r = x(R) mod n
        #   s = (r * a + m) / k mod n
        #   Extra Bitcoin rule from BIP 146:
        #     if s > n / 2 then s = n - s mod n
        # return (r, s)
        # Hints:
        #   n = the order of the curve secp256k1.GE.ORDER
        #   a = the private key
        #   m = the message value returned by digest()
        #   x(R) = the x-coordinate of the point R
        #   Use the built-in pow() function to turn division into multiplication!

        assert isinstance(key, int)

        n = secp256k1.GE.ORDER
        dA = key  # private key
        G = secp256k1.FAST_G

        k = randrange(1, n)

        R = G.mul(k)
        r = int(R.x) % n
        m = int.from_bytes(self.digest(index), "big")
        s = ((r * dA + m) * pow(k, -1, n)) % n

        if s > n / 2:
            s = n - s

        return (r, s)

    def sign_input(self, index, priv, pub, sighash=1):
        def encode_der(r, s):
            # Represent in DER format. Thebyte representations of r and s have length rounded up
            # (255 bits becomes 32 bytes and 256 bits becomes 33 bytes).
            # See BIP66
            # https://github.com/bitcoin/bips/blob/master/bip-0066.mediawiki
            rb = r.to_bytes((r.bit_length() + 8) // 8, "big")
            sb = s.to_bytes((s.bit_length() + 8) // 8, "big")
            return (
                b"\x30"
                + bytes([4 + len(rb) + len(sb), 2, len(rb)])
                + rb
                + bytes([2, len(sb)])
                + sb
            )

        (r, s) = self.compute_input_signature(index, priv)
        witness = Witness()
        witness.push_item(encode_der(r, s) + bytes([sighash]))
        witness.push_item(pub)

        self.witnesses.append(witness)

    def serialize(self):
        # YOUR CODE HERE
        main_result_byte = bytearray()
        inputs_count = len(self.inputs)
        outputs_count = len(self.outputs)

        # version
        main_result_byte.extend(pack("<I", self.version))

        # flags
        main_result_byte.extend(self.flags)

        # inputs
        temp_inputs_byte = bytearray()
        for i in range(inputs_count):
            temp_inputs_byte.extend(self.inputs[i].serialize())

        main_result_byte.extend(bytes([inputs_count]) + temp_inputs_byte)

        # outputs
        temp_outputs_byte = bytearray()
        for i in range(outputs_count):
            temp_outputs_byte.extend(self.outputs[i].serialize())

        main_result_byte.extend(bytes([outputs_count]) + temp_outputs_byte)

        # witnesses
        temp_witnesses_byte = bytearray()
        for i in range(len(self.witnesses)):
            temp_witnesses_byte.extend(self.witnesses[i].serialize())

        main_result_byte.extend(temp_witnesses_byte)
        main_result_byte.extend(pack("<I", self.locktime))

        return main_result_byte


tx = Transaction()
in0 = Input.from_output(txid, vout, value, scriptcode)
out0 = Output.from_options(
    "bc1qgghq08syehkym52ueu9nl5x8gth23vr8hurv9dyfcmhaqk4lrlgs28epwj", 100000000
)
# The output below is all the remaining change from this transaction, are you sure you want to send yourself all the change?
out1 = Output.from_options(addr, 61000000)
tx.inputs.append(in0)
tx.outputs.append(out0)
tx.outputs.append(out1)
tx.sign_input(0, priv, compressed_pub)

print(tx.serialize().hex())
