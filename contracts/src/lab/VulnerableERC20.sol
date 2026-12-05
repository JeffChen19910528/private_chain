// SPDX-License-Identifier: MIT
pragma solidity 0.8.20;

import "@openzeppelin/contracts/token/ERC20/ERC20.sol";

/// @notice INTENTIONALLY VULNERABLE - training target only. transfer() moves
/// the amount twice. (It reverts if the balance cannot cover both moves.)
contract VulnerableERC20 is ERC20 {
    constructor() ERC20("Vulnerable Token", "VTK") {
        // Refuse to exist anywhere but the local lab chain.
        require(block.chainid == 10, "lab chain only");
        _mint(msg.sender, 100 * 10 ** decimals());
    }

    function transfer(address _to, uint256 _amount) public override returns (bool) {
        _transfer(msg.sender, _to, _amount);
        _transfer(msg.sender, _to, _amount); // BUG: second debit
        return true;
    }
}
