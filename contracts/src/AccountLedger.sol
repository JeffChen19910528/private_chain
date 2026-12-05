// SPDX-License-Identifier: MIT
pragma solidity 0.8.20;

/// @notice Ether ledger used by the same-nonce double-spend demo.
/// Every operation is O(1): balances live directly in a mapping.
contract AccountLedger {
    mapping(address => bool) public hasAccount;
    mapping(address => uint256) private balances;

    event AccountCreated(address indexed owner, uint256 initialDeposit);
    event Deposited(address indexed owner, uint256 amount);
    event Withdrawn(address indexed owner, uint256 amount);
    event TransferCompleted(address indexed from, address indexed to, uint256 amount);

    modifier onlyHolder() {
        require(hasAccount[msg.sender], "no account");
        _;
    }

    function createAccount(uint256 initialDeposit) external payable {
        require(!hasAccount[msg.sender], "account exists");
        require(msg.value == initialDeposit, "incorrect deposit");
        hasAccount[msg.sender] = true;
        balances[msg.sender] = msg.value;
        emit AccountCreated(msg.sender, msg.value);
    }

    function deposit() external payable onlyHolder {
        balances[msg.sender] += msg.value;
        emit Deposited(msg.sender, msg.value);
    }

    function checkBalance() external view onlyHolder returns (uint256) {
        return balances[msg.sender];
    }

    function transfer(address to, uint256 amount) external onlyHolder {
        require(hasAccount[to], "recipient has no account");
        require(balances[msg.sender] >= amount, "insufficient balance");
        balances[msg.sender] -= amount;
        balances[to] += amount;
        emit TransferCompleted(msg.sender, to, amount);
    }

    function withdraw(uint256 amount) external onlyHolder {
        require(balances[msg.sender] >= amount, "insufficient balance");
        balances[msg.sender] -= amount; // effects before interaction (reentrancy)
        emit Withdrawn(msg.sender, amount);
        (bool ok, ) = msg.sender.call{value: amount}("");
        require(ok, "withdraw failed");
    }
}
