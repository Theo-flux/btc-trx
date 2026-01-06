# Bitcoin Transaction Builder

A Python implementation for building and signing raw Bitcoin SegWit (BIP-141/BIP-143) transactions from scratch.

## Overview

This project demonstrates how to construct, sign, and serialize Bitcoin transactions at a low level, implementing the core cryptographic operations without relying on high-level Bitcoin libraries.

## Features

- **SegWit Transaction Support**: Full implementation of BIP-141 (Segregated Witness) transaction format
- **BIP-143 Signing**: Implements the SegWit signature digest algorithm
- **ECDSA Signatures**: Custom implementation of secp256k1 elliptic curve signatures
- **DER Encoding**: Proper BIP-66 compliant signature encoding
- **Bech32 Address Support**: Works with native SegWit addresses (bc1...)

## Requirements

```bash
pip install bech32py
```

The project uses a custom secp256k1 implementation (included) based on Bitcoin Core's test framework.

## Project Structure

```
.
├── main.py              # Main transaction building script
├── secp256k1.py        # secp256k1 elliptic curve implementation
└── bech32/             # Bech32 address encoding library
```

## Key Components

### Transaction Class

The main `Transaction` class handles:
- Transaction version and locktime
- Input and output management
- Witness data structures
- Transaction serialization

### Signature Generation

The signing process implements:
1. **BIP-143 Digest**: Creates the message hash for SegWit transactions
2. **ECDSA Signature**: Generates (r, s) signature pairs using secp256k1
3. **Low-S Enforcement**: Implements BIP-146 for signature malleability prevention
4. **DER Encoding**: Converts signatures to Bitcoin's standard format

### Input/Output Handling

- **Inputs**: Reference previous transaction outputs (UTXOs)
- **Outputs**: Create new spendable outputs with Bech32 addresses
- **Witnesses**: Store signature and public key data separately (SegWit)

## Usage Example

```python
# Create a new transaction
tx = Transaction()

# Add input (spending from a previous transaction)
in0 = Input.from_output(
    txid="8a081631c920636ed71f9de5ca24cb9da316c2653f4dc87c9a1616451c53748e",
    vout=1,
    value=161000000,  # satoshis
    scriptcode="1976a914b234aee5ee74d7615c075b4fe81fd8ace54137f288ac"
)

# Add outputs
out0 = Output.from_options(
    "bc1qgghq08syehkym52ueu9nl5x8gth23vr8hurv9dyfcmhaqk4lrlgs28epwj",
    100000000  # 1 BTC
)
out1 = Output.from_options(
    "bc1qkg62ae0wwntkzhq8td87s87c4nj5zdlj2ga8j7",
    61000000  # Change output
)

# Add to transaction
tx.inputs.append(in0)
tx.outputs.append(out0)
tx.outputs.append(out1)

# Sign the input
private_key = 0x93485BBE0F0B2810937FC90E8145B2352B233FBD3DD7167525401DD30738503E
compressed_pubkey = bytes.fromhex("038cd0455a2719bf72dc1414ef8f1675cd09dfd24442cb32ae6e8c8bbf18aaf5af")
tx.sign_input(0, private_key, compressed_pubkey)

# Serialize and broadcast
raw_tx = tx.serialize().hex()
print(raw_tx)
```

## Transaction Flow

1. **Create Transaction**: Initialize with version 2 and SegWit flags (0x0001)
2. **Add Inputs**: Reference UTXOs to spend
3. **Add Outputs**: Specify recipients and amounts
4. **Sign Inputs**: For each input, create ECDSA signature
5. **Serialize**: Convert to raw hex format for broadcasting

## BIP Implementation Details

### BIP-141: Segregated Witness
- Separates signature data from transaction data
- Uses witness field instead of scriptSig for P2WPKH
- Marker (0x00) and flag (0x01) bytes indicate SegWit transaction

### BIP-143: Transaction Signature Verification
- New signature hash algorithm for SegWit
- Prevents quadratic hashing problem
- Hash includes: version, prevouts, sequences, outpoint, scriptCode, value, sequence, outputs, locktime, sighash

### BIP-146: Low-S Signatures
- Enforces s-value ≤ n/2 to prevent malleability
- If s > n/2, then s = n - s

### BIP-66: DER Signature Encoding
- Standard format for signature serialization
- Format: 0x30 [total-length] 0x02 [R-length] [R] 0x02 [S-length] [S]

## Security Notes

⚠️ **WARNING**: This implementation is for educational purposes only.

- Uses test-only secp256k1 implementation (not constant-time)
- No protection against side-channel attacks
- Random nonce generation uses Python's `randrange` (use `secrets` in production)
- Always test with testnet before mainnet
- Never reuse private keys
- Verify amounts carefully to avoid losing funds to fees

## ECDSA Signature Algorithm

```
k = random nonce in [1, n-1]
R = k * G (generator point)
r = x-coordinate of R (mod n)
m = message hash
s = (m + r * privateKey) / k (mod n)
if s > n/2: s = n - s
signature = (r, s)
```

## Fee Calculation

The difference between input value and output values becomes the miner fee:

```
Fee = Σ(inputs) - Σ(outputs)
```

In the example: 161,000,000 - (100,000,000 + 61,000,000) = 0 sats fee

**Note**: Always verify your fee calculation to avoid accidentally overpaying!

## Testing

1. Use Bitcoin testnet for testing
2. Verify transaction structure with `bitcoin-cli decoderawtransaction`
3. Test with small amounts first
4. Double-check addresses before broadcasting

## Resources

- [BIP-141: Segregated Witness](https://github.com/bitcoin/bips/blob/master/bip-0141.mediawiki)
- [BIP-143: Transaction Signature Verification](https://github.com/bitcoin/bips/blob/master/bip-0143.mediawiki)
- [BIP-146: Low-S Signatures](https://github.com/bitcoin/bips/blob/master/bip-0146.mediawiki)
- [BIP-66: DER Encoding](https://github.com/bitcoin/bips/blob/master/bip-0066.mediawiki)
- [Bitcoin Developer Guide](https://developer.bitcoin.org/devguide/)

## License

Based on Bitcoin Core's test framework (MIT License)

## Contributing

This is an educational project. For production use, consider established libraries like:
- `python-bitcoinlib`
- `bitcoinjs-lib` (JavaScript)
- Bitcoin Core RPC

## Disclaimer
This code is provided as-is for educational purposes. The authors are not responsible for any loss of funds resulting from the use of this code. Always verify transactions carefully and test thoroughly before using real funds.