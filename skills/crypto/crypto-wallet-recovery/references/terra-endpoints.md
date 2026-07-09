# Terra/Cosmos Blockchain Endpoints

## Terra Classic (LUNC) — Columbus-5

### Balance & Account
```
https://lcd.terra-classic.info/cosmos/bank/v1beta1/balances/{address}
https://terra-classic-lcd.publicnode.com/cosmos/bank/v1beta1/balances/{address}
```

### Staking
```
# Delegations by delegator
https://lcd.terra-classic.info/cosmos/staking/v1beta1/delegations/{delegator_addr}

# Unbonding delegations
https://lcd.terra-classic.info/cosmos/staking/v1beta1/unbonding_delegations/{delegator_addr}

# Validator info
https://lcd.terra-classic.info/cosmos/staking/v1beta1/validators/{validator_addr}
```

### Rewards
```
# All rewards for a delegator
https://lcd.terra-classic.info/cosmos/distribution/v1beta1/delegators/{addr}/rewards

# Total rewards (summed)
https://lcd.terra-classic.info/cosmos/distribution/v1beta1/delegators/{addr}/rewards?sum=true
```

### Web UI (Terra Finder)
```
https://finder.terra.money/mainnet/address/{address}    (LUNA Phoenix)
https://finder.terra.money/classic/address/{address}     (LUNC Classic)
```

## Terra 2.0 (LUNA) — Phoenix-1

```
# Balances
https://phoenix-lcd.terra.dev/cosmos/bank/v1beta1/balances/{address}

# Staking
https://phoenix-lcd.terra.dev/cosmos/staking/v1beta1/delegations/{addr}

# Web UI
https://finder.terra.money/mainnet/address/{address}
```

## Notes
- LCD endpoints often return 503 or redirect — retry with `-L` curl flag or alternate endpoint
- Terra Classic LCD may have rate limiting; PublicNode is more reliable
- Finder web UI is the most reliable for manual checking
