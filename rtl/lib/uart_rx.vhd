library ieee; use ieee.std_logic_1164.all;
entity uart_rx is
  generic (DIV : positive := 868);
  port (clk, rx : in std_logic; data : out std_logic_vector(7 downto 0); valid : out std_logic);
end entity;
architecture rtl of uart_rx is
  signal s : std_logic_vector(2 downto 0) := "111"; signal sh : std_logic_vector(7 downto 0) := (others => '0');
  signal cnt : natural range 0 to 2 * DIV := 0; signal n : natural range 0 to 9 := 0; signal busy : std_logic := '0';
begin
  data <= sh;
  process (clk) begin if rising_edge(clk) then
    s <= s(1 downto 0) & rx; valid <= '0';
    if busy = '0' then cnt <= DIV + DIV / 2 - 1; n <= 0; if s(2) = '0' then busy <= '1'; end if;
    elsif cnt /= 0 then cnt <= cnt - 1;
    else cnt <= DIV - 1; n <= n + 1;
      if n = 8 then busy <= '0'; valid <= s(2); else sh <= s(2) & sh(7 downto 1); end if;
    end if;
  end if; end process;
end architecture;
