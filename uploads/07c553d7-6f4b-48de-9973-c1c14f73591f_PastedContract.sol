// SPDX-License-Identifier: MIT
pragma solidity ^0.8.20;

contract AccessControlVulnerable {
    address public owner;

    constructor() {
        owner = msg.sender;
    }

    function changeOwner(address newOwner) external {
        owner = newOwner;
    }

    function withdrawAll() external {
        payable(msg.sender).transfer(address(this).balance);
    }

    receive() external payable {}
}