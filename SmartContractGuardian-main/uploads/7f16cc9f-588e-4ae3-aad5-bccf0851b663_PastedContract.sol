// SPDX-License-Identifier: MIT
pragma solidity ^0.8.20;

contract UncheckedCallVulnerable {
    mapping(address => uint256) public credits;

    function deposit() external payable {
        credits[msg.sender] += msg.value;
    }

    function pay(address payable recipient, uint256 amount) external {
        require(credits[msg.sender] >= amount, "Insufficient credit");

        credits[msg.sender] -= amount;

        recipient.call{value: amount}("");
    }

    receive() external payable {}
}